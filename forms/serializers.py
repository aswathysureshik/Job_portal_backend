
from rest_framework import serializers
from .models import Form, FormField


class FormSerializer(serializers.ModelSerializer):

    class Meta:
        model = Form
        fields = '__all__'

        read_only_fields = [
            'id',
            'created_by',
            'created_at',
            'updated_at'
        ]




class FormFieldSerializer(serializers.ModelSerializer):

    class Meta:
        model = FormField
        fields = '__all__'

        read_only_fields = [
            'id',
            'form',
            'created_at',
            'updated_at'
        ]

    def validate(self, data):

        field_type = data.get(
            'field_type',
            self.instance.field_type if self.instance else None
        )

        options = data.get(
            'options',
            self.instance.options if self.instance else None
        )

        label = data.get(
            'label',
            self.instance.label if self.instance else None
        )

        if not label or not label.strip():
            raise serializers.ValidationError({
                'label': 'Label cannot be empty.'
            })

        if field_type in ['MULTIPLE_CHOICE', 'CHECKBOXES', 'DROPDOWN']:

            if not isinstance(options, list) or len(options) == 0:
                raise serializers.ValidationError({
                    'options': 'Options are required for this field type.'
                })

            for option in options:
                if not isinstance(option, str) or not option.strip():
                    raise serializers.ValidationError({
                        'options': 'Each option must be a non-empty string.'
                    })

            cleaned_options = [option.strip() for option in options]

            if len(cleaned_options) != len(set(cleaned_options)):
                raise serializers.ValidationError({
                    'options': 'Duplicate options are not allowed.'
                })

            data['options'] = cleaned_options

        else:
            data['options'] = None

        return data
