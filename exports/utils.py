
import os
import re
import zipfile

from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from django.utils import timezone
from django.core.files.storage import default_storage

from forms.models import FormField


def get_safe_filename(file_name, default_name):

    if not file_name:
        return default_name

    file_name = str(file_name).replace('\\', '/')
    file_name = os.path.basename(file_name)

    return file_name or default_name


def add_text_row(sheet, values):

    # Strings only, without the control characters that Excel rejects
    sheet.append([
        '' if value is None else ILLEGAL_CHARACTERS_RE.sub('', str(value))
        for value in values
    ])

    # Type 's' is a plain string, so =1+1 is never evaluated
    for cell in sheet[sheet.max_row]:
        cell.data_type = 's'
        cell.quotePrefix = True


DETAIL_HEADERS = [
    'Application ID',
    'Applied Date',
    'Account or Guest',
    'Applicant Name',
    'Email',
    'Phone',
    'Address',
    'Education Level',
    'Qualification',
    'Experience (Years)',
    'Skills',
]


def sheet_title(job):

    # Excel allows 31 characters, and none of these: [ ] : * ? / \
    title = re.sub(r'[\[\]:*?/\\]', ' ', job.title)

    return f'{job.id} {title}'[:31].strip()


def answer_text(answer):

    if answer is None:
        return ''

    if answer.value_list is not None:
        return '; '.join(str(item) for item in answer.value_list)

    if answer.value_date is not None:
        return answer.value_date.strftime('%d %b %Y')

    if answer.value_number is not None:
        return f'{answer.value_number.normalize():f}'

    return answer.value_text or answer.file_original_name or ''


def add_job_sheet(workbook, job, applications):

    # (application id, question id) -> answer
    answers = {}

    for application in applications:
        for answer in application.applicationanswer_set.all():
            answers[(application.id, answer.form_field_id)] = answer

    # A hidden question only gets a column if somebody answered it
    answered = {question_id for _, question_id in answers}

    questions = [
        question
        for question in FormField.objects.filter(
            form_id=job.form_id
        ).order_by('sort_order')
        if not question.is_hidden or question.id in answered
    ]

    sheet = workbook.create_sheet(sheet_title(job))

    add_text_row(
        sheet,
        DETAIL_HEADERS + [question.label for question in questions]
    )

    for cell in sheet[1]:
        cell.font = Font(bold=True)

    for application in applications:

        details = [
            application.id,
            timezone.localtime(application.applied_at).strftime('%d %b %Y'),
            application.get_applied_as_display(),
            application.full_name,
            application.email,
            application.phone,
            application.address,
            application.get_education_level_display(),
            application.qualification,
            application.experience_years,
            application.skills,
        ]

        replies = [
            answer_text(answers.get((application.id, question.id)))
            for question in questions
        ]

        add_text_row(sheet, details + replies)

    for number in range(1, sheet.max_column + 1):
        sheet.column_dimensions[get_column_letter(number)].width = 25


def generate_applicant_excel(applications):

    workbook = Workbook()

    # Group the applications by job
    jobs = {}

    for application in applications:
        jobs.setdefault(application.job, []).append(application)

    summary = workbook.active
    summary.title = 'Summary'

    add_text_row(summary, [
        'Company',
        applications[0].job.company.name if applications else ''
    ])
    add_text_row(summary, [
        'Export date', timezone.localdate().strftime('%d %b %Y')
    ])

    for job, job_applications in jobs.items():
        add_text_row(summary, [job.title, len(job_applications)])
        add_job_sheet(workbook, job, job_applications)

    for column in ['A', 'B']:
        summary.column_dimensions[column].width = 35

    excel_file = BytesIO()

    workbook.save(excel_file)
    excel_file.seek(0)

    return excel_file


def generate_applicant_zip(applications):

    # Create ZIP file in memory
    zip_buffer = BytesIO()

    # Generate Excel file
    excel_file = generate_applicant_excel(applications)

    missing_files = []

    with zipfile.ZipFile(
        zip_buffer,
        'w',
        zipfile.ZIP_DEFLATED
    ) as zip_file:

        # Add Excel file
        zip_file.writestr(
            'Applicants.xlsx',
            excel_file.getvalue()
        )

        for application in applications:

            # Add resume
            if application.resume_path:

                if default_storage.exists(application.resume_path):

                    with default_storage.open(
                        application.resume_path, 'rb'
                    ) as file:

                        file_name = get_safe_filename(
                            application.resume_original_name,
                            'resume'
                        )

                        zip_file.writestr(
                            f'Resumes/{application.id}_{file_name}',
                            file.read()
                        )

                else:
                    missing_files.append(
                        application.resume_path
                    )

            # Add uploaded answer files
            answers = application.applicationanswer_set.all()

            for answer in answers:

                if answer.file_path:

                    if default_storage.exists(answer.file_path):

                        with default_storage.open(
                            answer.file_path, 'rb'
                        ) as file:

                            file_name = get_safe_filename(
                                answer.file_original_name,
                                'uploaded_file'
                            )

                            zip_file.writestr(
                                f'Answer_Files/{application.id}_{answer.id}_{file_name}',
                                file.read()
                            )

                    else:
                        missing_files.append(
                            answer.file_path
                        )

    zip_buffer.seek(0)

    return zip_buffer, missing_files
