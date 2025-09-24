from django.urls import path, include

urlpatterns = [
    path('api/', include('data_handler.urls')),
]