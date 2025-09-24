from rest_framework import serializers
from .models import SynchronizedData, TestObservationReport

class SynchronizedDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = SynchronizedData
        fields = ['id', 'source_id', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

class TestObservationReportSerializer(serializers.ModelSerializer):
    """
    Serializer for the TestObservationReport model.
    """
    class Meta:
        model = TestObservationReport
        fields = '__all__'