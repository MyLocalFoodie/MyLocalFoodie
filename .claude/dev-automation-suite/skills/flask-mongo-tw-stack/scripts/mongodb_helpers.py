#!/usr/bin/env python3
"""
MongoDB Helper Utilities for Flask-MongoEngine Applications

Provides common database operations, connection management, and query helpers.
"""

from mongoengine import connect, disconnect, Q
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure
import logging

logger = logging.getLogger(__name__)


def init_mongodb(app):
    """
    Initialize MongoDB connection with MongoEngine
    
    Args:
        app: Flask application instance
        
    Returns:
        Connection object
    """
    try:
        mongodb_settings = {
            'host': app.config.get('MONGODB_HOST', 'localhost'),
            'port': app.config.get('MONGODB_PORT', 27017),
            'db': app.config.get('MONGODB_DB'),
            'username': app.config.get('MONGODB_USERNAME'),
            'password': app.config.get('MONGODB_PASSWORD'),
            'authentication_source': app.config.get('MONGODB_AUTH_SOURCE', 'admin'),
            'connect': True,
            'maxPoolSize': 50,
            'minPoolSize': 10,
            'serverSelectionTimeoutMS': 5000
        }
        
        connection = connect(**mongodb_settings)
        logger.info(f"MongoDB connected successfully to {mongodb_settings['db']}")
        return connection
        
    except (ServerSelectionTimeoutError, ConnectionFailure) as e:
        logger.error(f"MongoDB connection failed: {str(e)}")
        raise


def disconnect_mongodb():
    """Safely disconnect from MongoDB"""
    try:
        disconnect()
        logger.info("MongoDB disconnected successfully")
    except Exception as e:
        logger.error(f"Error disconnecting from MongoDB: {str(e)}")


def safe_query(model, query_dict, single=False, order_by=None, limit=None):
    """
    Safely execute a MongoEngine query with error handling
    
    Args:
        model: MongoEngine Document class
        query_dict: Dictionary of query parameters
        single: Return single result (first()) instead of list
        order_by: Sort order (e.g., '-created_at')
        limit: Maximum number of results
        
    Returns:
        Query result or None on error
    """
    try:
        query = model.objects(**query_dict)
        
        if order_by:
            query = query.order_by(order_by)
        
        if limit:
            query = query.limit(limit)
        
        return query.first() if single else list(query)
        
    except Exception as e:
        logger.error(f"Query error on {model.__name__}: {str(e)}")
        return None


def bulk_create(model, data_list):
    """
    Bulk create multiple documents
    
    Args:
        model: MongoEngine Document class
        data_list: List of dictionaries with document data
        
    Returns:
        List of created documents
    """
    try:
        documents = [model(**data) for data in data_list]
        model.objects.insert(documents)
        logger.info(f"Bulk created {len(documents)} {model.__name__} documents")
        return documents
    except Exception as e:
        logger.error(f"Bulk create error: {str(e)}")
        return []


def paginate_query(model, query_dict, page=1, per_page=20, order_by='-created_at'):
    """
    Paginate query results
    
    Args:
        model: MongoEngine Document class
        query_dict: Dictionary of query parameters
        page: Page number (1-indexed)
        per_page: Results per page
        order_by: Sort order
        
    Returns:
        Dictionary with results, pagination info, and metadata
    """
    try:
        query = model.objects(**query_dict)
        total = query.count()
        
        skip = (page - 1) * per_page
        results = list(query.order_by(order_by).skip(skip).limit(per_page))
        
        return {
            'results': results,
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'has_prev': page > 1,
            'has_next': page * per_page < total
        }
    except Exception as e:
        logger.error(f"Pagination error: {str(e)}")
        return {
            'results': [],
            'page': page,
            'per_page': per_page,
            'total': 0,
            'pages': 0,
            'has_prev': False,
            'has_next': False
        }


def search_documents(model, search_term, search_fields, query_dict=None, limit=50):
    """
    Search documents across multiple fields
    
    Args:
        model: MongoEngine Document class
        search_term: Search term
        search_fields: List of field names to search
        query_dict: Additional query parameters
        limit: Maximum results
        
    Returns:
        List of matching documents
    """
    try:
        # Build Q objects for each field
        q_objects = [Q(**{f"{field}__icontains": search_term}) for field in search_fields]
        
        # Combine with OR
        combined_q = q_objects[0]
        for q in q_objects[1:]:
            combined_q |= q
        
        # Apply additional filters if provided
        if query_dict:
            query = model.objects(**query_dict).filter(combined_q)
        else:
            query = model.objects.filter(combined_q)
        
        return list(query.limit(limit))
        
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        return []


def aggregate_pipeline(collection_name, pipeline):
    """
    Execute aggregation pipeline using PyMongo
    
    Args:
        collection_name: Name of the collection
        pipeline: Aggregation pipeline
        
    Returns:
        List of aggregation results
    """
    try:
        from flask import current_app
        db = current_app.extensions['mongoengine'][0]
        collection = db[collection_name]
        return list(collection.aggregate(pipeline))
    except Exception as e:
        logger.error(f"Aggregation error: {str(e)}")
        return []


def validate_object_id(object_id):
    """
    Validate MongoDB ObjectId format
    
    Args:
        object_id: String to validate
        
    Returns:
        Boolean indicating validity
    """
    from bson import ObjectId
    from bson.errors import InvalidId
    
    try:
        ObjectId(object_id)
        return True
    except (InvalidId, TypeError):
        return False


def get_or_404(model, **kwargs):
    """
    Get document or raise 404 error
    
    Args:
        model: MongoEngine Document class
        **kwargs: Query parameters
        
    Returns:
        Document instance
        
    Raises:
        werkzeug.exceptions.NotFound
    """
    from werkzeug.exceptions import NotFound
    
    document = model.objects(**kwargs).first()
    if not document:
        raise NotFound(f"{model.__name__} not found")
    return document


def soft_delete(document):
    """
    Soft delete a document by setting is_deleted flag
    
    Args:
        document: MongoEngine document instance
        
    Returns:
        Updated document
    """
    from datetime import datetime
    
    document.is_deleted = True
    document.deleted_at = datetime.utcnow()
    document.save()
    return document


def restore_document(document):
    """
    Restore a soft-deleted document
    
    Args:
        document: MongoEngine document instance
        
    Returns:
        Updated document
    """
    document.is_deleted = False
    document.deleted_at = None
    document.save()
    return document
