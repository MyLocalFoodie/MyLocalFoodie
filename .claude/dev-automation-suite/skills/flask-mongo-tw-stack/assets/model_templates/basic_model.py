"""
Basic MongoEngine Model Template

This template provides a foundation for creating MongoEngine models
with common fields and methods.
"""

from mongoengine import Document, StringField, EmailField, DateTimeField, BooleanField
from datetime import datetime


class ModelTemplate(Document):
    """
    Base model template with common fields and methods
    
    Customize this template for your specific model needs.
    """
    
    # Meta configuration
    meta = {
        'collection': 'model_template_collection',
        'indexes': [
            'created_at',
            'updated_at',
            {'fields': ['is_active', 'created_at'], 'unique': False}
        ],
        'ordering': ['-created_at']
    }
    
    # Basic fields
    name = StringField(required=True, max_length=100)
    description = StringField(max_length=500)
    
    # Email field (optional)
    email = EmailField(unique=True, sparse=True)
    
    # Status field
    is_active = BooleanField(default=True)
    is_deleted = BooleanField(default=False)
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    deleted_at = DateTimeField()
    
    def save(self, *args, **kwargs):
        """
        Override save to update timestamp
        
        This ensures updated_at is always current when saving.
        """
        self.updated_at = datetime.utcnow()
        return super(ModelTemplate, self).save(*args, **kwargs)
    
    def to_dict(self):
        """
        Convert model to dictionary for JSON serialization
        
        Returns:
            Dictionary representation of the model
        """
        return {
            'id': str(self.id),
            'name': self.name,
            'description': self.description,
            'email': self.email,
            'is_active': self.is_active,
            'is_deleted': self.is_deleted,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'deleted_at': self.deleted_at.isoformat() if self.deleted_at else None
        }
    
    def soft_delete(self):
        """
        Soft delete the document
        
        Sets is_deleted flag and deleted_at timestamp instead of
        permanently removing the document.
        """
        self.is_deleted = True
        self.deleted_at = datetime.utcnow()
        self.save()
    
    def restore(self):
        """Restore a soft-deleted document"""
        self.is_deleted = False
        self.deleted_at = None
        self.save()
    
    def deactivate(self):
        """Mark document as inactive"""
        self.is_active = False
        self.save()
    
    def activate(self):
        """Mark document as active"""
        self.is_active = True
        self.save()
    
    @classmethod
    def get_active(cls):
        """
        Get all active documents
        
        Returns:
            QuerySet of active documents
        """
        return cls.objects(is_active=True, is_deleted=False)
    
    @classmethod
    def get_by_name(cls, name):
        """
        Get document by name
        
        Args:
            name: Document name
            
        Returns:
            Document instance or None
        """
        return cls.objects(name=name).first()
    
    def __str__(self):
        """String representation"""
        return f"{self.__class__.__name__}(name={self.name})"
    
    def __repr__(self):
        """Developer-friendly representation"""
        return f"<{self.__class__.__name__} id={self.id} name={self.name}>"
