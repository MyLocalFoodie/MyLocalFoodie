#!/usr/bin/env python3
"""
Model Validation and Testing Utilities

Provides tools for validating MongoEngine models and testing database operations.
"""

from mongoengine import Document
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def validate_model_structure(model_class):
    """
    Validate MongoEngine model structure and configuration
    
    Args:
        model_class: MongoEngine Document class
        
    Returns:
        Dictionary with validation results
    """
    issues = []
    warnings = []
    
    # Check if it's a valid Document class
    if not issubclass(model_class, Document):
        issues.append(f"{model_class.__name__} is not a MongoEngine Document")
        return {'valid': False, 'issues': issues, 'warnings': warnings}
    
    # Check meta configuration
    meta = getattr(model_class, '_meta', {})
    
    if 'collection' not in meta:
        warnings.append("No collection name specified in meta")
    
    if 'indexes' not in meta:
        warnings.append("No indexes defined - consider adding for performance")
    
    # Check for common fields
    fields = model_class._fields
    
    if 'created_at' not in fields:
        warnings.append("No created_at timestamp field")
    
    if 'updated_at' not in fields:
        warnings.append("No updated_at timestamp field")
    
    # Check for to_dict method
    if not hasattr(model_class, 'to_dict'):
        warnings.append("No to_dict() method defined for serialization")
    
    # Check for custom save method
    if 'save' in model_class.__dict__:
        logger.info(f"{model_class.__name__} has custom save method")
    
    return {
        'valid': len(issues) == 0,
        'issues': issues,
        'warnings': warnings,
        'model': model_class.__name__
    }


def test_model_crud(model_class, test_data):
    """
    Test basic CRUD operations on a model
    
    Args:
        model_class: MongoEngine Document class
        test_data: Dictionary with test data
        
    Returns:
        Dictionary with test results
    """
    results = {
        'create': False,
        'read': False,
        'update': False,
        'delete': False,
        'errors': []
    }
    
    test_doc = None
    
    try:
        # CREATE
        test_doc = model_class(**test_data)
        test_doc.save()
        results['create'] = True
        logger.info(f"Created test document: {test_doc.id}")
        
        # READ
        retrieved = model_class.objects(id=test_doc.id).first()
        if retrieved:
            results['read'] = True
            logger.info("Successfully retrieved document")
        
        # UPDATE
        if hasattr(test_doc, 'updated_at'):
            original_time = test_doc.updated_at
        
        test_doc.save()  # Trigger update
        
        if hasattr(test_doc, 'updated_at'):
            if test_doc.updated_at > original_time:
                results['update'] = True
                logger.info("Successfully updated document")
        else:
            results['update'] = True
        
        # DELETE
        test_doc.delete()
        deleted_check = model_class.objects(id=test_doc.id).first()
        if not deleted_check:
            results['delete'] = True
            logger.info("Successfully deleted document")
        
    except Exception as e:
        error_msg = f"CRUD test error: {str(e)}"
        results['errors'].append(error_msg)
        logger.error(error_msg)
        
        # Cleanup
        if test_doc and test_doc.id:
            try:
                test_doc.delete()
            except:
                pass
    
    results['success'] = all([
        results['create'],
        results['read'],
        results['update'],
        results['delete']
    ])
    
    return results


def validate_required_fields(model_class):
    """
    List all required fields in a model
    
    Args:
        model_class: MongoEngine Document class
        
    Returns:
        List of required field names
    """
    required_fields = []
    
    for field_name, field in model_class._fields.items():
        if field.required:
            required_fields.append({
                'name': field_name,
                'type': field.__class__.__name__
            })
    
    return required_fields


def check_model_indexes(model_class):
    """
    Analyze model indexes
    
    Args:
        model_class: MongoEngine Document class
        
    Returns:
        Dictionary with index information
    """
    meta = getattr(model_class, '_meta', {})
    indexes = meta.get('indexes', [])
    
    index_info = {
        'count': len(indexes),
        'indexes': [],
        'recommendations': []
    }
    
    for idx in indexes:
        if isinstance(idx, str):
            index_info['indexes'].append({
                'fields': [idx],
                'unique': False,
                'type': 'single'
            })
        elif isinstance(idx, dict):
            index_info['indexes'].append({
                'fields': idx.get('fields', []),
                'unique': idx.get('unique', False),
                'type': 'compound' if len(idx.get('fields', [])) > 1 else 'single'
            })
    
    # Check for commonly queried fields
    fields = model_class._fields
    
    if 'email' in fields and not any('email' in str(idx) for idx in indexes):
        index_info['recommendations'].append("Consider indexing 'email' field")
    
    if 'created_at' in fields and not any('created_at' in str(idx) for idx in indexes):
        index_info['recommendations'].append("Consider indexing 'created_at' for time-based queries")
    
    return index_info


def generate_sample_data(model_class, count=5):
    """
    Generate sample data for a model (basic fields only)
    
    Args:
        model_class: MongoEngine Document class
        count: Number of samples to generate
        
    Returns:
        List of sample data dictionaries
    """
    from mongoengine import StringField, IntField, FloatField, BooleanField, DateTimeField
    
    samples = []
    
    for i in range(count):
        sample = {}
        
        for field_name, field in model_class._fields.items():
            if field_name in ['id', '_id']:
                continue
            
            if field.required:
                if isinstance(field, StringField):
                    sample[field_name] = f"sample_{field_name}_{i}"
                elif isinstance(field, IntField):
                    sample[field_name] = i
                elif isinstance(field, FloatField):
                    sample[field_name] = float(i)
                elif isinstance(field, BooleanField):
                    sample[field_name] = i % 2 == 0
                elif isinstance(field, DateTimeField):
                    sample[field_name] = datetime.utcnow()
        
        samples.append(sample)
    
    return samples


def validate_relationships(model_class):
    """
    Check ReferenceField and relationship definitions
    
    Args:
        model_class: MongoEngine Document class
        
    Returns:
        Dictionary with relationship information
    """
    from mongoengine import ReferenceField, ListField
    
    relationships = {
        'references': [],
        'reverse_references': [],
        'warnings': []
    }
    
    for field_name, field in model_class._fields.items():
        if isinstance(field, ReferenceField):
            relationships['references'].append({
                'field': field_name,
                'target': field.document_type.__name__,
                'required': field.required
            })
            
            if not field.required:
                relationships['warnings'].append(
                    f"Optional reference '{field_name}' may cause null reference issues"
                )
    
    return relationships


if __name__ == "__main__":
    print("Model validation utilities loaded")
    print("Import this module to use validation functions")
