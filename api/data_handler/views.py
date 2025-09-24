from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, generics
from .models import SynchronizedData, TestObservationReport
from .serializers import SynchronizedDataSerializer, TestObservationReportSerializer

class DataHandlerView(APIView):
    def post(self, request):
        serializer = SynchronizedDataSerializer(data=request.data)
        if serializer.is_valid():
            source_id = serializer.validated_data.get('source_id')
            instance, created = SynchronizedData.objects.update_or_create(
                source_id=source_id,
                defaults={'content': serializer.validated_data.get('content')}
            )
            response_serializer = SynchronizedDataSerializer(instance)
            if created:
                return Response(response_serializer.data, status=status.HTTP_201_CREATED)
            else:
                return Response(response_serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def get(self, request, source_id=None):
        if source_id:
            try:
                data = SynchronizedData.objects.get(source_id=source_id)
                serializer = SynchronizedDataSerializer(data)
                return Response(serializer.data)
            except SynchronizedData.DoesNotExist:
                return Response({"error": "Data not found"}, status=status.HTTP_404_NOT_FOUND)
        else:
            all_data = SynchronizedData.objects.all()
            serializer = SynchronizedDataSerializer(all_data, many=True)
            return Response(serializer.data)

# New Views for the Test Observation Report
class TestObservationReportListCreateView(generics.ListCreateAPIView):
    """
    API view to list all reports or create a new one.
    """
    queryset = TestObservationReport.objects.all()
    serializer_class = TestObservationReportSerializer

class TestObservationReportDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    API view to retrieve, update, or delete a single report by its ID.
    """
    queryset = TestObservationReport.objects.all()
    serializer_class = TestObservationReportSerializer
    lookup_field = 'pk' # 'pk' is the primary key (id)