from rest_framework import serializers
from .models import Defect

class SubmitDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'version', 'title', 'description', 'steps', 'tester_email']


class PODefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'steps', 'assigned_to']
        read_only_fields = ['id', 'status', 'version', 'title', 'description', 'steps', 'assigned_to']


class DeveloperDefectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Defect
        fields = ['id', 'version', 'status', 'severity', 'priority', 'title', 'description', 'assigned_to']
        read_only_fields = ['id', 'version', 'status', 'severity', 'priority', 'title', 'description']