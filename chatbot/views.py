from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from .rag_engine import get_rag_engine

class ChatQueryView(APIView):
    """Handle chat queries with RAG - Protected endpoint"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Process user question and return answer"""
        
        # Get question from request
        question = request.data.get('question', '').strip()
        
        if not question:
            return Response({
                'success': False,
                'error': 'Question is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Get RAG engine
            rag_engine = get_rag_engine()
            
            # Process query
            result = rag_engine.query(question)
            
            # Add user info to response
            result['user'] = {
                'id': request.user.id,
                'email': request.user.email,
                'username': request.user.username
            }
            
            return Response(result, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': f'An error occurred: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class HealthCheckView(APIView):
    """Check if RAG engine is ready - Public endpoint"""
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Health check endpoint"""
        try:
            rag_engine = get_rag_engine()
            return Response({
                'status': 'healthy',
                'message': 'ShopEase RAG Engine is running',
                'knowledge_base_size': len(rag_engine.documents)
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'status': 'unhealthy',
                'error': str(e)
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)