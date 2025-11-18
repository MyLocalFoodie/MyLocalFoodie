#-------------------------------------------------------------#
#           models/payroll/payslip_models.py                  #
#                                                             #
#    Database Models for Payroll Calculator                   #
#    FIXED: Added strict=False to handle schema evolution     #
#-------------------------------------------------------------#

from mongoengine import Document, fields
from datetime import datetime
from decimal import Decimal


class Employee(Document):
    """
    Employee master record - Payroll view
    Stores core employee information and employment details

    
    NOTE: This model only defines fields used by the payroll system.
    The actual employees collection contains additional fields used by
    other features (venue management, authentication, permissions, etc.)
    The strict=False setting allows this model to coexist with those fields.
    """
    # Core identifiers
    linking_id = fields.StringField(required=True, unique=True)
    payroll_id = fields.StringField(required=True, unique=True)
    company_name = fields.StringField(required=True)
    
    # Personal information
    first_name = fields.StringField(required=True)
    last_name = fields.StringField(required=True)
    address = fields.StringField()
    email = fields.EmailField()
    phone = fields.StringField()
    
    # Employment details
    employment_type = fields.StringField(
        required=True,
        choices=['full_time', 'part_time', 'casual']
    )
    pay_type = fields.StringField(
        required=True,
        choices=['hourly', 'salary']
    )
    hired_date = fields.DateTimeField()
    
    # Rate information (only one will be populated based on pay_type)
    hourly_rate = fields.DecimalField(precision=2)
    per_annum_rate = fields.DecimalField(precision=2)
    fortnight_rate = fields.DecimalField(precision=2)
    monthly_rate = fields.DecimalField(precision=2)
    
    # Tax settings
    tax_free_threshold = fields.BooleanField(default=True)
    
    # Timestamps
    created_at = fields.DateTimeField(default=datetime.now)
    updated_at = fields.DateTimeField(default=datetime.now)
    
    meta = {
        'collection': 'employees',
        'indexes': [
            'payroll_id',
            'linking_id',
            'company_name'
        ],
        'strict': False
    }
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.payroll_id})"


class LeaveEntitlements(Document):
    """
    Employee leave balances and accruals
    Tracks holiday and sick leave
    """
    employee = fields.ReferenceField(Employee, required=True)
    payroll_id = fields.StringField(required=True)
    
    # Holiday leave (Annual leave in Australia)
    holiday_accrued = fields.DecimalField(precision=2, default=Decimal('0'))
    holiday_taken = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # Sick leave (Personal leave in Australia)
    sick_accrued = fields.DecimalField(precision=2, default=Decimal('0'))
    sick_taken = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # Timestamps
    created_at = fields.DateTimeField(default=datetime.now)
    updated_at = fields.DateTimeField(default=datetime.now)
    
    meta = {
        'collection': 'leave_entitlements',
        'indexes': [
            'payroll_id',
            'employee'
        ],
        'strict': False
    }
    
    def __str__(self):
        return f"Leave for {self.payroll_id}"


class AccruedEmployment(Document):
    """
    Year-to-date (YTD) employment tracking
    One record per employee per financial year
    """
    employee = fields.ReferenceField(Employee, required=True)
    payroll_id = fields.StringField(required=True)
    financial_year = fields.StringField(required=True)
    
    # Employment duration
    days_employed = fields.IntField(default=0)
    
    # YTD financial totals
    salary_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    super_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    tax_withheld_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # YTD leave accruals
    holiday_accrued_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    sick_accrued_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # YTD leave taken
    holiday_taken_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    sick_taken_ytd = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # Timestamps
    created_at = fields.DateTimeField(default=datetime.now)
    updated_at = fields.DateTimeField(default=datetime.now)
    
    meta = {
        'collection': 'accrued_employment',
        'indexes': [
            'payroll_id',
            'financial_year',
            ('employee', 'financial_year')
        ],
        'strict': False
    }
    
    def __str__(self):
        return f"YTD {self.financial_year} for {self.payroll_id}"


class PayPeriod(Document):
    """
    Individual pay period record (payslip)
    One record per employee per pay period
    """
    employee = fields.ReferenceField(Employee, required=True)
    payroll_id = fields.StringField(required=True)
    company_name = fields.StringField(required=True)
    
    # Period dates
    period_starting = fields.DateTimeField(required=True)
    period_ending = fields.DateTimeField(required=True)
    date_paid = fields.DateTimeField(required=True)
    weeks_in_cycle = fields.IntField(required=True)
    
    # Hours worked
    regular_hours = fields.DecimalField(precision=2, default=Decimal('0'))
    weekend_hours = fields.DecimalField(precision=2, default=Decimal('0'))
    overtime_hours = fields.DecimalField(precision=2, default=Decimal('0'))
    total_hours = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # Leave taken this period
    holiday_hours_taken = fields.DecimalField(precision=2, default=Decimal('0'))
    sick_hours_taken = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # Financial calculations
    gross_earnings = fields.DecimalField(precision=2, required=True)
    net_payment = fields.DecimalField(precision=2, required=True)
    super_payments = fields.DecimalField(precision=2, required=True)
    tax_withheld = fields.DecimalField(precision=2, required=True)
    
    # Leave accrued this period
    annual_leave_accrued = fields.DecimalField(precision=2, default=Decimal('0'))
    sick_leave_accrued = fields.DecimalField(precision=2, default=Decimal('0'))
    
    # Timestamps
    created_at = fields.DateTimeField(default=datetime.now)
    updated_at = fields.DateTimeField(default=datetime.now)
    
    meta = {
        'collection': 'pay_periods',
        'indexes': [
            'payroll_id',
            'period_ending',
            'date_paid',
            ('employee', 'period_ending')
        ],
        'strict': False
    }
    
    def __str__(self):
        return f"Pay period {self.period_ending.strftime('%Y-%m-%d')} for {self.payroll_id}"