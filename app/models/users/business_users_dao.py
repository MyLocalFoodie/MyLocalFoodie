# -*- coding: utf-8 -*-
"""
app/models/users/business_users_dao.py

Business Users DAO / Service layer (MongoEngine-backed)

Goals
-----
- Preserve legacy PyMongo-style API and return shapes (plain dicts) while using
  MongoEngine models under the hood for schema and indexes.
- Keep performance behavior (index hints, $inc/$addToSet/$pull) by using
  the raw PyMongo collection where appropriate: BusinessUser._get_collection().

Public API
----------
- class BusinessUserModel
- class BusinessUserError(Exception)
- get_business_user_model()
- close_connections()    # retained for compatibility (no-op with MongoEngine)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

import mongoengine as me
from bson import ObjectId
from flask import g
from pymongo import ASCENDING
from pymongo.errors import BulkWriteError

from .business_users_models import BusinessUser

logger = logging.getLogger(__name__)

# Mapping used by batch accruals (parity with legacy)
LEAVE_TYPES = {
    "annual_leave": "holiday",
    "sick_leave": "sick",
    "personal_leave": "carers",
    "bereavement_leave": "bereavement",
}


# ----------------------------------------------------------------------
# Errors
# ----------------------------------------------------------------------
class BusinessUserError(Exception):
    """Domain exception for BusinessUser operations."""

    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details


# ----------------------------------------------------------------------
# DAO
# ----------------------------------------------------------------------
class BusinessUserModel:
    """
    Business User model for database operations (MongoEngine-backed, PyMongo-compatible).
    """

    def __init__(self, db=None):
        # MongoEngine manages connections globally; `db` kept for API parity.
        # Use the raw PyMongo collection for updates that require operators and hints.
        self.collection = BusinessUser._get_collection()

    # -----------------------
    # Utilities
    # -----------------------
    @staticmethod
    def _to_decimal(value: Union[Decimal, float, str, int]) -> Decimal:
        return value if isinstance(value, Decimal) else Decimal(str(value))

    @staticmethod
    def _handle_mongo_date(date_value: Union[datetime, Dict, str]) -> datetime:
        if isinstance(date_value, datetime):
            return date_value
        elif isinstance(date_value, dict) and "$date" in date_value:
            ds = date_value["$date"]
            if isinstance(ds, str):
                if ds.endswith("Z"):
                    ds = ds[:-1]
                return datetime.fromisoformat(ds)
            elif isinstance(ds, (int, float)):
                return datetime.fromtimestamp(ds / 1000.0, tz=timezone.utc)
        elif isinstance(date_value, str):
            try:
                return datetime.fromisoformat(date_value)
            except ValueError:
                try:
                    from dateutil import parser  # optional dependency if available
                    return parser.parse(date_value)
                except Exception as exc:
                    raise ValueError(f"Unsupported date string format: {date_value}") from exc
        raise ValueError(f"Unsupported date format: {type(date_value)}")

    # -----------------------
    # Find / Get
    # -----------------------
    def find_by_id(self, user_id: Union[str, ObjectId]) -> Optional[Dict]:
        try:
            oid = ObjectId(user_id) if isinstance(user_id, str) else user_id
            doc = BusinessUser.objects(id=oid).first()
            return doc.to_dict() if doc else None
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_id] {e}")
            return None

    def find_by_payroll_id(self, payroll_id: str) -> Optional[Dict]:
        try:
            doc = BusinessUser.objects(payroll_id=payroll_id).first()
            return doc.to_dict() if doc else None
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_payroll_id] {e}")
            return None

    def find_by_linking_id(self, linking_id: str) -> Optional[Dict]:
        try:
            doc = BusinessUser.objects(linking_id=linking_id).first()
            return doc.to_dict() if doc else None
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_linking_id] {e}")
            return None

    def find_by_email(self, email: str) -> Optional[Dict]:
        try:
            doc = BusinessUser.objects(work_email=email).first()
            return doc.to_dict() if doc else None
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_email] {e}")
            return None

    def find_by_company(self, company_id: str, active_only: bool = True) -> List[Dict]:
        """
        Returns a list[dict] and uses an index hint for parity/perf.
        """
        try:
            query = {"company_id": company_id}
            if active_only:
                query["status"] = {"$ne": "inactive"}

            return list(
                self.collection.find(query).hint([("company_id", ASCENDING), ("status", ASCENDING)])
            )
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_company] {e}")
            return []

    def find_by_venue(self, venue_id: str, active_only: bool = True) -> List[Dict]:
        try:
            query = {"venue_id": venue_id}
            if active_only:
                query["status"] = {"$ne": "inactive"}

            return list(
                self.collection.find(query).hint([("venue_id", ASCENDING), ("status", ASCENDING)])
            )
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_venue] {e}")
            return []

    def find_by_work_area(self, work_area_id: str, active_only: bool = True) -> List[Dict]:
        try:
            query = {"work_area_id": work_area_id}
            if active_only:
                query["status"] = {"$ne": "inactive"}

            return list(
                self.collection.find(query).hint([("work_area_id", ASCENDING), ("status", ASCENDING)])
            )
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_work_area] {e}")
            return []

    def find_by_role(self, role_id: str, company_id: Optional[str] = None) -> List[Dict]:
        try:
            query = {"role_id": role_id}
            if company_id:
                query["company_id"] = company_id
            return list(self.collection.find(query).hint([("role_id", ASCENDING)]))
        except Exception as e:
            logger.error(f"[BusinessUserModel.find_by_role] {e}")
            return []

    # -----------------------
    # Authentication
    # -----------------------
    def authenticate(self, payroll_id: str, password: str) -> Optional[Dict]:
        """
        Validates payroll ID format via utils, checks user existence, status, and password.
        """
        try:
            from app.utils.auth.auth_utils import check_password, validate_payroll_id

            if not validate_payroll_id(payroll_id):
                raise BusinessUserError("Invalid payroll ID format", error_code="INVALID_PAYROLL_ID")

            user = self.find_by_payroll_id(payroll_id)
            if not user:
                raise BusinessUserError("Invalid payroll ID or password", error_code="AUTH_FAILED")

            if user.get("status") == "inactive":
                raise BusinessUserError("Account is inactive or has been disabled", error_code="ACCOUNT_INACTIVE")

            if not check_password(user.get("password", ""), password):
                raise BusinessUserError("Invalid payroll ID or password", error_code="AUTH_FAILED")

            return user
        except BusinessUserError:
            raise
        except Exception as e:
            logger.error(f"[BusinessUserModel.authenticate] {e}")
            return None

    # -----------------------
    # Create / Update / Delete
    # -----------------------
    def create(self, user_data: Dict) -> Optional[str]:
        try:
            from app.utils.auth.auth_utils import hash_password, validate_payroll_id

            required = [
                "payroll_id", "company_id", "company_name", "venue_id", "venue_name",
                "work_area_id", "work_area_name", "role_id", "role_name",
                "first_name", "last_name", "work_email", "password",
            ]
            missing = [f for f in required if f not in user_data]
            if missing:
                raise BusinessUserError(
                    f"Missing required fields: {', '.join(missing)}", error_code="MISSING_FIELDS"
                )

            if not validate_payroll_id(user_data["payroll_id"]):
                raise BusinessUserError(
                    f"Invalid payroll ID format: {user_data['payroll_id']}",
                    error_code="INVALID_PAYROLL_ID",
                )

            if self.find_by_payroll_id(user_data["payroll_id"]):
                raise BusinessUserError(
                    f"User with payroll ID already exists: {user_data['payroll_id']}",
                    error_code="DUPLICATE_PAYROLL_ID",
                )

            if self.find_by_email(user_data["work_email"]):
                raise BusinessUserError(
                    f"User with email already exists: {user_data['work_email']}",
                    error_code="DUPLICATE_EMAIL",
                )

            # Prepare payload
            payload = dict(user_data)
            payload["password"] = hash_password(payload["password"])
            payload["created_at"] = datetime.utcnow()
            payload["status"] = payload.get("status", "active")

            # Defaults (parity with legacy)
            payload.setdefault(
                "employment_details",
                {"hired_date": datetime.utcnow(), "employment_type": "full time", "pay_type": "salary", "pay_rate": {}},
            )
            payload.setdefault(
                "leave_entitlements",
                {
                    "holiday_accrued": 0,
                    "holiday_taken": 0,
                    "sick_accrued": 0,
                    "sick_taken": 0,
                    "carers_accrued": 0,
                    "carers_taken": 0,
                    "bereavement_accrued": 0,
                    "bereavement_taken": 0,
                    "maternity_entitlement": 0,
                    "maternity_taken": 0,
                    "unpaid_leave_taken": 0,
                },
            )
            payload.setdefault(
                "accrued_employment",
                {"days_employed": 0, "unpaid_leave": 0, "tax_withheld": 0, "salary_ytd": 0, "tax_withheld_ytd": 0},
            )

            doc = BusinessUser.from_dict(payload)
            doc.save()
            return str(doc.id)
        except me.NotUniqueError as e:
            logger.error(f"[BusinessUserModel.create] Duplicate key: {e}")
            raise BusinessUserError("User with duplicate key already exists", error_code="DUPLICATE_KEY", details=str(e))
        except BusinessUserError:
            raise
        except Exception as e:
            logger.error(f"[BusinessUserModel.create] {e}")
            raise BusinessUserError("Failed to create user", error_code="CREATE_FAILED", details=str(e))

    def update(self, user_id: Union[str, ObjectId], update_data: Dict) -> bool:
        try:
            oid = ObjectId(user_id) if isinstance(user_id, str) else user_id
            data = dict(update_data or {})
            for k in ["_id", "payroll_id", "created_at"]:
                data.pop(k, None)

            if "password" in data:
                from app.utils.auth.auth_utils import hash_password

                data["password"] = hash_password(data["password"])

            data["updated_at"] = datetime.utcnow()
            res = self.collection.update_one({"_id": oid}, {"$set": data})
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update] {e}")
            return False

    def update_by_payroll_id(self, payroll_id: str, update_data: Dict) -> bool:
        try:
            data = dict(update_data or {})
            for k in ["_id", "payroll_id", "created_at"]:
                data.pop(k, None)

            if "password" in data:
                from app.utils.auth.auth_utils import hash_password

                data["password"] = hash_password(data["password"])

            data["updated_at"] = datetime.utcnow()
            res = self.collection.update_one({"payroll_id": payroll_id}, {"$set": data})
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_by_payroll_id] {e}")
            return False

    def update_employment_details(self, payroll_id: str, employment_details: Dict) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"employment_details": employment_details, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_employment_details] {e}")
            return False

    def update_leave_entitlements(self, payroll_id: str, leave_entitlements: Dict) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"leave_entitlements": leave_entitlements, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_leave_entitlements] {e}")
            return False

    def update_accrued_employment(self, payroll_id: str, accrued_employment: Dict) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"accrued_employment": accrued_employment, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_accrued_employment] {e}")
            return False

    def deactivate(self, payroll_id: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"status": "inactive", "deactivated_at": datetime.utcnow(), "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.deactivate] {e}")
            return False

    def reactivate(self, payroll_id: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {
                    "$set": {"status": "active", "reactivated_at": datetime.utcnow(), "updated_at": datetime.utcnow()},
                    "$unset": {"deactivated_at": ""},
                },
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.reactivate] {e}")
            return False

    def delete(self, payroll_id: str) -> bool:
        try:
            res = self.collection.delete_one({"payroll_id": payroll_id})
            return res.deleted_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.delete] {e}")
            return False

    # -----------------------
    # Security / Activity
    # -----------------------
    def change_password(self, payroll_id: str, new_password: str) -> bool:
        try:
            from app.utils.auth.auth_utils import hash_password

            hpw = hash_password(new_password)
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"password": hpw, "password_updated_at": datetime.utcnow(), "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.change_password] {e}")
            return False

    def update_last_login(self, payroll_id: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id}, {"$set": {"last_login": datetime.utcnow()}}
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_last_login] {e}")
            return False

    # -----------------------
    # Permissions
    # -----------------------
    def add_permission(self, payroll_id: str, permission: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$addToSet": {"permissions": permission}, "$set": {"updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.add_permission] {e}")
            return False

    def remove_permission(self, payroll_id: str, permission: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$pull": {"permissions": permission}, "$set": {"updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.remove_permission] {e}")
            return False

    def get_permissions(self, payroll_id: str) -> List[str]:
        try:
            doc = self.collection.find_one({"payroll_id": payroll_id}, {"permissions": 1})
            return doc.get("permissions", []) if doc else []
        except Exception as e:
            logger.error(f"[BusinessUserModel.get_permissions] {e}")
            return []

    # -----------------------
    # Assignments
    # -----------------------
    def assign_to_venue(self, payroll_id: str, venue_id: str, venue_name: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"venue_id": venue_id, "venue_name": venue_name, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.assign_to_venue] {e}")
            return False

    def assign_to_work_area(self, payroll_id: str, work_area_id: str, work_area_name: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"work_area_id": work_area_id, "work_area_name": work_area_name, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.assign_to_work_area] {e}")
            return False

    def assign_role(self, payroll_id: str, role_id: str, role_name: str) -> bool:
        try:
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"role_id": role_id, "role_name": role_name, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.assign_role] {e}")
            return False

    # -----------------------
    # Payroll / Leave summaries
    # -----------------------
    def get_leave_summary(self, payroll_id: str) -> Optional[Dict]:
        try:
            user = self.find_by_payroll_id(payroll_id)
            if not user:
                return None
            from app.utils.payroll.accrualRates_utils import get_user_leave_summary

            return get_user_leave_summary(user)
        except Exception as e:
            logger.error(f"[BusinessUserModel.get_leave_summary] {e}")
            return None

    def get_payroll_details(self, payroll_id: str, pay_frequency: str = "fortnightly") -> Optional[Dict]:
        try:
            user = self.find_by_payroll_id(payroll_id)
            if not user:
                return None

            employment_details = user.get("employment_details", {})
            pay_rate = employment_details.get("pay_rate", {})
            annual_salary = self._to_decimal(pay_rate.get("per_annum_rate", 0))

            from app.utils.payroll.taxRates_utils import calculate_period_amounts, get_user_ytd_amounts

            period_amounts = calculate_period_amounts(annual_salary, pay_frequency)
            ytd_amounts = get_user_ytd_amounts(user)

            return {"period_amounts": period_amounts, "ytd_amounts": ytd_amounts}
        except Exception as e:
            logger.error(f"[BusinessUserModel.get_payroll_details] {e}")
            return None

    # -----------------------
    # Search
    # -----------------------
    def search_users(
        self,
        company_id: Optional[str] = None,
        venue_id: Optional[str] = None,
        work_area_id: Optional[str] = None,
        role_id: Optional[str] = None,
        search_text: Optional[str] = None,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100,
    ) -> Dict[str, Any]:
        try:
            pipeline: List[Dict[str, Any]] = []
            match_stage: Dict[str, Any] = {}

            if company_id:
                match_stage["company_id"] = company_id
            if venue_id:
                match_stage["venue_id"] = venue_id
            if work_area_id:
                match_stage["work_area_id"] = work_area_id
            if role_id:
                match_stage["role_id"] = role_id
            if active_only:
                match_stage["status"] = {"$ne": "inactive"}
            if match_stage:
                pipeline.append({"$match": match_stage})

            if search_text:
                rx = {"$regex": search_text, "$options": "i"}
                pipeline.append(
                    {
                        "$match": {
                            "$or": [
                                {"first_name": rx},
                                {"last_name": rx},
                                {"preferred_name": rx},
                                {"work_email": rx},
                                {"payroll_id": rx},
                            ]
                        }
                    }
                )

            pipeline.append({"$sort": {"last_name": 1, "first_name": 1}})
            pipeline.append({"$facet": {"total": [{"$count": "count"}], "users": [{"$skip": skip}, {"$limit": limit}]}})

            hint = None
            if company_id and active_only:
                hint = [("company_id", ASCENDING), ("status", ASCENDING)]
            elif venue_id and active_only:
                hint = [("venue_id", ASCENDING), ("status", ASCENDING)]
            elif work_area_id and active_only:
                hint = [("work_area_id", ASCENDING), ("status", ASCENDING)]
            elif role_id:
                hint = [("role_id", ASCENDING)]

            cursor = self.collection.aggregate(pipeline, hint=hint) if hint else self.collection.aggregate(pipeline)
            result = list(cursor)
            if not result:
                return {"users": [], "total": 0}

            data = result[0]
            return {"users": data.get("users", []), "total": (data.get("total", [{"count": 0}])[0]["count"] if data.get("total") else 0)}
        except Exception as e:
            logger.error(f"[BusinessUserModel.search_users] {e}")
            return {"users": [], "total": 0}

    # -----------------------
    # YTD / Leave increments
    # -----------------------
    def update_ytd_earnings(self, payroll_id: str, amount: Union[Decimal, float, str]) -> bool:
        try:
            amount_float = float(self._to_decimal(amount))
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$inc": {"accrued_employment.salary_ytd": amount_float}, "$set": {"updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_ytd_earnings] {e}")
            return False

    def update_ytd_tax(self, payroll_id: str, amount: Union[Decimal, float, str]) -> bool:
        try:
            amount_float = float(self._to_decimal(amount))
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$inc": {"accrued_employment.tax_withheld_ytd": amount_float}, "$set": {"updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_ytd_tax] {e}")
            return False

    def record_leave_accrual(self, payroll_id: str, leave_type: str, hours: Union[Decimal, float, str]) -> bool:
        try:
            hours_float = float(self._to_decimal(hours))
            if leave_type not in ["holiday", "sick", "carers", "bereavement"]:
                logger.error(f"[BusinessUserModel.record_leave_accrual] Invalid leave type: {leave_type}")
                return False
            field = f"leave_entitlements.{leave_type}_accrued"
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$inc": {field: hours_float}, "$set": {"updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.record_leave_accrual] {e}")
            return False

    def record_leave_taken(self, payroll_id: str, leave_type: str, hours: Union[Decimal, float, str]) -> bool:
        try:
            hours_float = float(self._to_decimal(hours))
            if leave_type not in ["holiday", "sick", "carers", "bereavement"]:
                logger.error(f"[BusinessUserModel.record_leave_taken] Invalid leave type: {leave_type}")
                return False
            field = f"leave_entitlements.{leave_type}_taken"
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$inc": {field: hours_float}, "$set": {"updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.record_leave_taken] {e}")
            return False

    def update_days_employed(self, payroll_id: str) -> bool:
        try:
            user = self.find_by_payroll_id(payroll_id)
            if not user:
                return False

            hired_date = user.get("employment_details", {}).get("hired_date")
            if not hired_date:
                return False

            try:
                if isinstance(hired_date, dict) and "$date" in hired_date:
                    hired_date = self._handle_mongo_date(hired_date)
                elif isinstance(hired_date, str):
                    hired_date = datetime.fromisoformat(hired_date.rstrip("Z"))
            except ValueError as e:
                logger.error(f"[BusinessUserModel.update_days_employed] Invalid date format: {e}")
                return False

            days_employed = (datetime.utcnow() - hired_date).days
            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$set": {"accrued_employment.days_employed": days_employed, "updated_at": datetime.utcnow()}},
            )
            return res.modified_count > 0
        except Exception as e:
            logger.error(f"[BusinessUserModel.update_days_employed] {e}")
            return False

    def batch_update_accruals(self, company_id: str) -> Dict[str, int]:
        """
        Batch update (bi-weekly accrual) for all active users in a company.
        """
        try:
            query = {"company_id": company_id, "status": {"$ne": "inactive"}}
            users = list(self.collection.find(query))

            success_count = 0
            failed_count = 0
            bulk_ops: List[Any] = []

            # Lazy imports for payroll utils
            from app.utils.payroll.accrualRates_utils import calculate_service_period, calculate_leave_accrual

            for user in users:
                try:
                    payroll_id = user.get("payroll_id")
                    employment_details = user.get("employment_details", {})
                    employment_type = employment_details.get("employment_type", "full time")
                    hired_date = employment_details.get("hired_date")
                    if not hired_date:
                        continue

                    try:
                        if isinstance(hired_date, dict) and "$date" in hired_date:
                            hired_date = self._handle_mongo_date(hired_date)
                        elif isinstance(hired_date, str):
                            hired_date = datetime.fromisoformat(hired_date.rstrip("Z"))
                    except ValueError:
                        logger.warning(f"[BusinessUserModel.batch_update_accruals] Invalid date for {payroll_id}; skipping")
                        failed_count += 1
                        continue

                    # FTE rules
                    fte = 1.0
                    if employment_type == "part time":
                        hours_per_week = employment_details.get("hours_per_week", 38)
                        try:
                            fte = min(1.0, float(hours_per_week) / 38.0)
                        except Exception:
                            fte = 1.0
                    elif employment_type == "casual":
                        fte = 0.0

                    if fte <= 0:
                        continue

                    service_years = calculate_service_period(hired_date)

                    # Calculate increments per 26 fortnights
                    update_inc: Dict[str, float] = {}
                    for standard_type, db_field in LEAVE_TYPES.items():
                        accrual = calculate_leave_accrual(self._to_decimal(fte), self._to_decimal(service_years), standard_type)
                        bi_weekly = accrual / 26
                        update_inc[f"leave_entitlements.{db_field}_accrued"] = float(bi_weekly)

                    days_employed = (datetime.utcnow() - hired_date).days

                    bulk_ops.append(
                        {
                            "filter": {"payroll_id": payroll_id},
                            "update": {"$inc": update_inc, "$set": {"accrued_employment.days_employed": days_employed, "updated_at": datetime.utcnow()}},
                        }
                    )
                    success_count += 1
                except Exception as e:
                    logger.error(f"[BusinessUserModel.batch_update_accruals] User {user.get('payroll_id')}: {e}")
                    failed_count += 1

            # Execute with bulk_write for efficiency (ordered=False)
            if bulk_ops:
                try:
                    pym_coll = self.collection
                    from pymongo import UpdateOne

                    pym_coll.bulk_write(
                        [UpdateOne(op["filter"], op["update"]) for op in bulk_ops],
                        ordered=False,
                    )
                except BulkWriteError as bwe:
                    logger.error(f"[BusinessUserModel.batch_update_accruals] Bulk write error: {bwe.details}")
                    # Not adjusting counters further; already accounted per user above.

            return {"success_count": success_count, "failed_count": failed_count, "total_users": len(users)}
        except Exception as e:
            logger.error(f"[BusinessUserModel.batch_update_accruals] {e}")
            return {"success_count": 0, "failed_count": 0, "total_users": 0, "error": str(e)}

    # -----------------------
    # Payslips / Payments
    # -----------------------
    def generate_payslip(
        self,
        payroll_id: str,
        pay_date: datetime,
        pay_period_start: datetime,
        pay_period_end: datetime,
        pay_frequency: str = "fortnightly",
    ) -> Dict[str, Any]:
        try:
            user = self.find_by_payroll_id(payroll_id)
            if not user:
                return {"success": False, "error": "User not found"}

            employment_details = user.get("employment_details", {})
            pay_rate = employment_details.get("pay_rate", {})
            annual_salary = self._to_decimal(pay_rate.get("per_annum_rate", 0))

            from app.utils.payroll.taxRates_utils import calculate_period_amounts, get_user_ytd_amounts
            from app.utils.payroll.accrualRates_utils import get_user_leave_summary

            period_amounts = calculate_period_amounts(annual_salary, pay_frequency)
            ytd_amounts = get_user_ytd_amounts(user)
            leave_summary = get_user_leave_summary(user)

            def _fmt(d: datetime) -> str:
                return d.strftime("%Y-%m-%d") if isinstance(d, datetime) else str(d)

            return {
                "success": True,
                "employee": {
                    "payroll_id": user.get("payroll_id"),
                    "first_name": user.get("first_name"),
                    "last_name": user.get("last_name"),
                    "preferred_name": user.get("preferred_name"),
                    "position": user.get("role_name"),
                    "department": user.get("work_area_name"),
                },
                "company": {"name": user.get("company_name"), "venue": user.get("venue_name")},
                "payment": {
                    "pay_date": _fmt(pay_date),
                    "pay_period_start": _fmt(pay_period_start),
                    "pay_period_end": _fmt(pay_period_end),
                    "pay_frequency": pay_frequency,
                },
                "earnings": {
                    "gross": float(period_amounts["gross"]),
                    "tax": float(period_amounts["tax"]),
                    "net": float(period_amounts["net"]),
                    "super": float(period_amounts["super"]),
                    "hourly_rate": float(period_amounts["hourly_rate"]),
                    "hours": float(period_amounts["hours"]),
                },
                "ytd": {
                    "gross": float(ytd_amounts["earnings"]),
                    "tax": float(ytd_amounts["tax"]),
                    "super": float(ytd_amounts["super"]),
                },
                "leave": leave_summary,
            }
        except Exception as e:
            logger.error(f"[BusinessUserModel.generate_payslip] {e}")
            return {"success": False, "error": str(e)}

    def record_payment(self, payroll_id: str, payment_data: Dict[str, Any]) -> bool:
        try:
            required = ["pay_date", "pay_period_start", "pay_period_end", "gross", "tax", "net", "super", "reference"]
            missing = [f for f in required if f not in payment_data]
            if missing:
                logger.error(f"[BusinessUserModel.record_payment] Missing fields: {', '.join(missing)}")
                return False

            payment = dict(payment_data)
            payment["recorded_at"] = datetime.utcnow()

            res = self.collection.update_one(
                {"payroll_id": payroll_id},
                {"$push": {"payments": payment}, "$set": {"updated_at": datetime.utcnow()}},
            )
            if res.modified_count > 0:
                # Update YTD amounts as side-effect, parity with legacy
                self.update_ytd_earnings(payroll_id, payment["gross"])
                self.update_ytd_tax(payroll_id, payment["tax"])
                logger.info(f"[BusinessUserModel.record_payment] Recorded {payment.get('reference')} for {payroll_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"[BusinessUserModel.record_payment] {e}")
            return False

    def get_payment_history(self, payroll_id: str, limit: int = 10) -> List[Dict]:
        try:
            doc = self.collection.find_one({"payroll_id": payroll_id}, {"payments": 1})
            if not doc:
                return []
            payments = doc.get("payments", []) or []
            payments.sort(key=lambda x: x.get("pay_date", ""), reverse=True)
            return payments[:limit]
        except Exception as e:
            logger.error(f"[BusinessUserModel.get_payment_history] {e}")
            return []

    # -----------------------
    # Raw DB access (optional)
    # -----------------------
    def _get_db(self):
        """Expose the underlying DB handle if a caller needs it."""
        return me.connection.get_db()


# ----------------------------------------------------------------------
# Module-level helpers (parity with legacy imports)
# ----------------------------------------------------------------------
def get_business_user_model(db=None) -> BusinessUserModel:
    """
    Request-scoped singleton via flask.g to avoid redundant instantiation.
    """
    if hasattr(g, "business_user_model"):
        return g.business_user_model
    model = BusinessUserModel(db)
    g.business_user_model = model
    return model


def close_connections(exception=None):
    """
    No explicit client handles to close with MongoEngine.
    Retained to preserve teardown registrations in the app.
    """
    # Intentionally a no-op
    return None
