"""
Staff Directory Services
Business logic for employee directory operations.

Auto-Discovery Compliance:
- SERVICE_NAMESPACE: "staff_directory"
- SERVICE_EXPORTS: Explicit exports for services registry
"""

from typing import Tuple, List, Dict, Any, Optional
from models import get_db
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# Services Registry Configuration
# ============================================================================

SERVICE_NAMESPACE = "staff_directory"
SERVICE_PRIORITY = 100


class DirectoryService:
    """
    Service class for staff directory operations.

    Provides methods for retrieving and managing employee directory data
    with role-based access control.
    """

    def __init__(self):
        """Initialize the directory service."""
        self.db = get_db()

    def get_business_directory(
        self,
        user_role: str,
        business_id: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Get business-wide employee directory.

        Args:
            user_role: Role of the requesting user
            business_id: Optional business ID for filtering

        Returns:
            Tuple of (employee_list, error_message)
            - employee_list: List of employee dictionaries
            - error_message: Error string or None if successful
        """
        try:
            query = {}
            if business_id:
                query['business_id'] = business_id

            # Fetch all employees in the business
            employees = list(self.db.users.find(query))

            # Remove sensitive fields based on role
            cleaned_employees = self._clean_employee_data(employees, user_role)

            return cleaned_employees, None

        except Exception as e:
            logger.error(f"Error fetching business directory: {e}")
            return [], str(e)

    def get_work_area_directory(
        self,
        work_area_id: Optional[str]
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Get work area-specific employee directory.

        Args:
            work_area_id: ID of the work area to filter by

        Returns:
            Tuple of (employee_list, error_message)
            - employee_list: List of employee dictionaries
            - error_message: Error string or None if successful
        """
        try:
            if not work_area_id:
                return [], "Work area ID not provided"

            # Fetch employees in the specified work area
            employees = list(self.db.users.find({'work_area_id': work_area_id}))

            # Clean employee data for standard roles
            cleaned_employees = self._clean_employee_data(employees, 'default')

            return cleaned_employees, None

        except Exception as e:
            logger.error(f"Error fetching work area directory: {e}")
            return [], str(e)

    def get_employee_by_id(
        self,
        employee_id: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get a single employee by ID.

        Args:
            employee_id: Unique identifier for the employee

        Returns:
            Tuple of (employee_data, error_message)
            - employee_data: Employee dictionary or None if not found
            - error_message: Error string or None if successful
        """
        try:
            employee = self.db.users.find_one({'user_id': employee_id})

            if not employee:
                return None, f"Employee with ID {employee_id} not found"

            return employee, None

        except Exception as e:
            logger.error(f"Error fetching employee {employee_id}: {e}")
            return None, str(e)

    def can_edit_employee(
        self,
        user_role: str,
        user_id: str,
        employee_id: str
    ) -> bool:
        """
        Check if a user can edit an employee's profile.

        Args:
            user_role: Role of the requesting user
            user_id: ID of the requesting user
            employee_id: ID of the employee to edit

        Returns:
            Boolean indicating edit permission
        """
        # Only Executive Management can edit employee profiles
        if user_role != 'Executive Management':
            return False

        # Users cannot edit their own profiles through this interface
        if user_id == employee_id:
            return False

        return True

    def _clean_employee_data(
        self,
        employees: List[Dict[str, Any]],
        user_role: str
    ) -> List[Dict[str, Any]]:
        """
        Remove sensitive fields from employee data based on role.

        Args:
            employees: List of employee dictionaries
            user_role: Role of the requesting user

        Returns:
            List of cleaned employee dictionaries
        """
        # Define sensitive fields per role
        sensitive_fields = {
            'Executive Management': [],  # Can see all fields
            'Senior Management': ['password', 'salt', 'password_hash'],
            'Management': ['password', 'salt', 'password_hash', 'payrate', 'salary'],
            'default': [
                'password', 'salt', 'password_hash', 'payrate', 'salary',
                'emergency_contact', 'bank_details', 'tax_file_number'
            ]
        }

        fields_to_remove = sensitive_fields.get(user_role, sensitive_fields['default'])

        cleaned = []
        for emp in employees:
            # Create a copy to avoid modifying the original
            emp_copy = emp.copy()

            # Remove sensitive fields
            for field in fields_to_remove:
                emp_copy.pop(field, None)

            # Remove MongoDB _id for JSON serialization
            emp_copy.pop('_id', None)

            cleaned.append(emp_copy)

        return cleaned

    def search_employees(
        self,
        query: str,
        user_role: str,
        business_id: Optional[str] = None,
        work_area_id: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Search for employees by name, email, or position.

        Args:
            query: Search query string
            user_role: Role of the requesting user
            business_id: Optional business ID for filtering
            work_area_id: Optional work area ID for filtering

        Returns:
            Tuple of (search_results, error_message)
        """
        try:
            search_filter = {
                '$or': [
                    {'first_name': {'$regex': query, '$options': 'i'}},
                    {'last_name': {'$regex': query, '$options': 'i'}},
                    {'email': {'$regex': query, '$options': 'i'}},
                    {'position': {'$regex': query, '$options': 'i'}}
                ]
            }

            # Add business/work area filters based on role
            if business_id and user_role in ['Executive Management', 'Senior Management']:
                search_filter['business_id'] = business_id
            elif work_area_id:
                search_filter['work_area_id'] = work_area_id

            employees = list(self.db.users.find(search_filter))
            cleaned_employees = self._clean_employee_data(employees, user_role)

            return cleaned_employees, None

        except Exception as e:
            logger.error(f"Error searching employees: {e}")
            return [], str(e)

    def update_employee(
        self,
        employee_id: str,
        update_data: Dict[str, Any],
        user_role: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Update employee information.

        Args:
            employee_id: ID of the employee to update
            update_data: Dictionary of fields to update
            user_role: Role of the requesting user

        Returns:
            Tuple of (success, error_message)
        """
        try:
            # Only Executive Management can update employees
            if user_role != 'Executive Management':
                return False, "Insufficient permissions to update employee"

            # Prevent updating sensitive authentication fields
            protected_fields = ['password', 'password_hash', 'salt', 'user_id']
            for field in protected_fields:
                update_data.pop(field, None)

            result = self.db.users.update_one(
                {'user_id': employee_id},
                {'$set': update_data}
            )

            if result.modified_count == 0:
                return False, "No changes made or employee not found"

            return True, None

        except Exception as e:
            logger.error(f"Error updating employee {employee_id}: {e}")
            return False, str(e)

    def get_directory_stats(
        self,
        business_id: Optional[str] = None,
        work_area_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get statistics about the directory.

        Args:
            business_id: Optional business ID for filtering
            work_area_id: Optional work area ID for filtering

        Returns:
            Dictionary with directory statistics
        """
        try:
            query = {}
            if business_id:
                query['business_id'] = business_id
            elif work_area_id:
                query['work_area_id'] = work_area_id

            total_employees = self.db.users.count_documents(query)

            # Get status breakdown
            status_breakdown = {}
            if total_employees > 0:
                pipeline = [
                    {'$match': query},
                    {'$group': {'_id': '$status', 'count': {'$sum': 1}}}
                ]
                for result in self.db.users.aggregate(pipeline):
                    status_breakdown[result['_id']] = result['count']

            return {
                'total_employees': total_employees,
                'status_breakdown': status_breakdown,
                'last_updated': 'real-time'
            }

        except Exception as e:
            logger.error(f"Error getting directory stats: {e}")
            return {
                'total_employees': 0,
                'status_breakdown': {},
                'error': str(e)
            }


# ============================================================================
# Services Registry Exports
# ============================================================================

# Services registry explicit exports
SERVICE_EXPORTS = {
    "DirectoryService": DirectoryService,
}
