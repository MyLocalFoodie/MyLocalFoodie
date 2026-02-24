"""
Advanced MongoEngine Model Template with Relationships

This template demonstrates relationships, embedded documents, and
advanced MongoEngine features.
"""

from mongoengine import (
    Document, EmbeddedDocument, 
    StringField, EmailField, IntField, FloatField, DateTimeField, 
    BooleanField, ListField, ReferenceField, EmbeddedDocumentField,
    DictField, URLField
)
from datetime import datetime


class Address(EmbeddedDocument):
    """
    Embedded address document
    
    Embedded documents are stored within the parent document
    and don't have their own collection.
    """
    
    street = StringField(required=True, max_length=200)
    city = StringField(required=True, max_length=100)
    state = StringField(max_length=100)
    postal_code = StringField(max_length=20)
    country = StringField(required=True, max_length=100, default='Australia')
    
    def to_dict(self):
        """Convert embedded document to dictionary"""
        return {
            'street': self.street,
            'city': self.city,
            'state': self.state,
            'postal_code': self.postal_code,
            'country': self.country
        }


class ContactInfo(EmbeddedDocument):
    """Embedded contact information"""
    
    phone = StringField(max_length=20)
    mobile = StringField(max_length=20)
    email = EmailField()
    website = URLField()
    
    def to_dict(self):
        """Convert contact info to dictionary"""
        return {
            'phone': self.phone,
            'mobile': self.mobile,
            'email': self.email,
            'website': self.website
        }


class Company(Document):
    """
    Company model demonstrating embedded documents
    
    This is the "parent" document that will be referenced by Employee.
    """
    
    meta = {
        'collection': 'companies',
        'indexes': [
            'name',
            'company_id',
            'created_at',
            {'fields': ['status', 'created_at'], 'unique': False}
        ]
    }
    
    # Identification
    company_id = StringField(required=True, unique=True)
    name = StringField(required=True, max_length=200)
    legal_name = StringField(max_length=200)
    
    # Embedded documents
    address = EmbeddedDocumentField(Address)
    contact_info = EmbeddedDocumentField(ContactInfo)
    
    # Other fields
    industry = StringField(max_length=100)
    employee_count = IntField(default=0)
    annual_revenue = FloatField()
    
    # Status
    status = StringField(
        required=True,
        choices=['active', 'inactive', 'pending', 'suspended'],
        default='active'
    )
    
    # Metadata
    metadata = DictField()
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    def save(self, *args, **kwargs):
        """Override save to update timestamp"""
        self.updated_at = datetime.utcnow()
        return super(Company, self).save(*args, **kwargs)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': str(self.id),
            'company_id': self.company_id,
            'name': self.name,
            'legal_name': self.legal_name,
            'address': self.address.to_dict() if self.address else None,
            'contact_info': self.contact_info.to_dict() if self.contact_info else None,
            'industry': self.industry,
            'employee_count': self.employee_count,
            'annual_revenue': self.annual_revenue,
            'status': self.status,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __str__(self):
        return f"Company(name={self.name})"


class Employee(Document):
    """
    Employee model demonstrating relationships
    
    This model references the Company model and includes
    various field types and validation.
    """
    
    meta = {
        'collection': 'employees',
        'indexes': [
            'email',
            'employee_id',
            'company',
            {'fields': ['company', 'status'], 'unique': False},
            {'fields': ['company', 'department'], 'unique': False}
        ],
        'ordering': ['-created_at']
    }
    
    # Identification
    employee_id = StringField(required=True, unique=True)
    email = EmailField(required=True, unique=True)
    
    # Personal information
    first_name = StringField(required=True, max_length=100)
    last_name = StringField(required=True, max_length=100)
    middle_name = StringField(max_length=100)
    date_of_birth = DateTimeField()
    
    # Address (embedded)
    address = EmbeddedDocumentField(Address)
    
    # Contact
    phone = StringField(max_length=20)
    mobile = StringField(max_length=20)
    
    # Employment details
    company = ReferenceField(Company, required=True, reverse_delete_rule=2)  # CASCADE
    department = StringField(max_length=100)
    position = StringField(max_length=100)
    manager = ReferenceField('self')  # Self-reference for manager
    
    # Employment dates
    hire_date = DateTimeField()
    termination_date = DateTimeField()
    
    # Compensation
    salary = FloatField()
    hourly_rate = FloatField()
    
    # Status
    status = StringField(
        required=True,
        choices=['active', 'inactive', 'on_leave', 'terminated'],
        default='active'
    )
    
    # Skills (list of strings)
    skills = ListField(StringField(max_length=50))
    
    # Certifications (list of strings)
    certifications = ListField(StringField(max_length=100))
    
    # Emergency contact (embedded)
    emergency_contact = DictField()
    
    # Additional metadata
    metadata = DictField()
    
    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    def save(self, *args, **kwargs):
        """Override save to update timestamp"""
        self.updated_at = datetime.utcnow()
        return super(Employee, self).save(*args, **kwargs)
    
    @property
    def full_name(self):
        """Get employee's full name"""
        parts = [self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        parts.append(self.last_name)
        return ' '.join(parts)
    
    @property
    def is_active(self):
        """Check if employee is active"""
        return self.status == 'active'
    
    def to_dict(self, include_company=True):
        """
        Convert model to dictionary
        
        Args:
            include_company: Whether to include full company data
        """
        result = {
            'id': str(self.id),
            'employee_id': self.employee_id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'middle_name': self.middle_name,
            'full_name': self.full_name,
            'date_of_birth': self.date_of_birth.isoformat() if self.date_of_birth else None,
            'address': self.address.to_dict() if self.address else None,
            'phone': self.phone,
            'mobile': self.mobile,
            'department': self.department,
            'position': self.position,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
            'termination_date': self.termination_date.isoformat() if self.termination_date else None,
            'salary': self.salary,
            'hourly_rate': self.hourly_rate,
            'status': self.status,
            'skills': self.skills,
            'certifications': self.certifications,
            'emergency_contact': self.emergency_contact,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        # Add company information
        if include_company and self.company:
            result['company'] = {
                'id': str(self.company.id),
                'company_id': self.company.company_id,
                'name': self.company.name
            }
        else:
            result['company_id'] = str(self.company.id) if self.company else None
        
        # Add manager information
        if self.manager:
            result['manager'] = {
                'id': str(self.manager.id),
                'employee_id': self.manager.employee_id,
                'full_name': self.manager.full_name
            }
        
        return result
    
    @classmethod
    def get_by_company(cls, company):
        """
        Get all employees for a company
        
        Args:
            company: Company instance or ID
            
        Returns:
            QuerySet of employees
        """
        return cls.objects(company=company, status='active')
    
    @classmethod
    def get_by_department(cls, company, department):
        """
        Get employees by department
        
        Args:
            company: Company instance or ID
            department: Department name
            
        Returns:
            QuerySet of employees
        """
        return cls.objects(company=company, department=department, status='active')
    
    def add_skill(self, skill):
        """
        Add a skill to the employee
        
        Args:
            skill: Skill name
        """
        if skill not in self.skills:
            self.skills.append(skill)
            self.save()
    
    def remove_skill(self, skill):
        """
        Remove a skill from the employee
        
        Args:
            skill: Skill name
        """
        if skill in self.skills:
            self.skills.remove(skill)
            self.save()
    
    def terminate(self, termination_date=None):
        """
        Terminate employee
        
        Args:
            termination_date: Date of termination (defaults to now)
        """
        self.status = 'terminated'
        self.termination_date = termination_date or datetime.utcnow()
        self.save()
    
    def __str__(self):
        return f"Employee(name={self.full_name}, id={self.employee_id})"
