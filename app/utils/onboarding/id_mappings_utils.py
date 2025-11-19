"""
id_mappings.py
--------------
This module provides functions for generating IDs.
It uses:
  - get_new_sequence(): for local (work area–based) linking IDs,
  - get_global_sequence(): for a global payroll sequence,
  - generate_linking_id_with_seq() and generate_payroll_id_with_seq() which accept a sequence number.
"""

import os
import re
import logging
from pymongo import MongoClient

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# SECURITY: Use environment variable for MongoDB connection
# DO NOT hardcode credentials in source code
MONGODB_URI = os.getenv("MONGODB_URI")
if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI environment variable is not set. Cannot establish database connection.")

client = MongoClient(MONGODB_URI)
db = client["MyCookBook"]
business_users = db["business_users"]

def get_new_sequence(employee_data):
    """
    Determines the new 6-digit sequence for linking_id based on the employee's work area.
    Scans business_users for documents with linking_ids starting with the prefix derived from company_id and work_area_id.
    If found, returns max + 111111; otherwise, returns 111111.
    """
    company_id = employee_data.get("company_id", "")
    work_area_id = employee_data.get("work_area_id", "")
    company_num = company_id.split("-")[-1] if "-" in company_id else "0000"
    work_area_num = work_area_id.split("-")[-1] if "-" in work_area_id else "0000"
    linking_prefix = f"EMP-{company_num}-{work_area_num}-"
    regex_pattern = f"^{re.escape(linking_prefix)}(\\d{{6}})$"
    max_seq = 0
    cursor = business_users.find({"linking_id": {"$regex": regex_pattern}})
    for doc in cursor:
        linking_id = doc.get("linking_id", "")
        match = re.match(regex_pattern, linking_id)
        if match:
            try:
                seq = int(match.group(1))
                if seq > max_seq:
                    max_seq = seq
            except Exception:
                logger.exception("Error parsing sequence from linking_id.")
    new_seq = max_seq + 111111 if max_seq > 0 else 111111
    logger.debug(f"For linking prefix '{linking_prefix}', max_seq={max_seq}, new_seq={new_seq}")
    return new_seq

def get_global_sequence():
    """
    Determines the new 6-digit global sequence for payroll_id generation by scanning all payroll_ids in business_users.
    Returns one greater than the maximum found, or 111111 if none exists.
    """
    regex_pattern = r"^[D][A-Z]-(\d{6})$"
    max_seq = 0
    cursor = business_users.find({"payroll_id": {"$regex": regex_pattern}})
    for doc in cursor:
        payroll_id = doc.get("payroll_id", "")
        match = re.match(regex_pattern, payroll_id)
        if match:
            try:
                seq = int(match.group(1))
                if seq > max_seq:
                    max_seq = seq
            except Exception:
                logger.exception("Error parsing sequence from payroll_id.")
    new_seq = max_seq + 1 if max_seq > 0 else 111111
    logger.debug(f"Global payroll sequence: max_seq={max_seq}, new_seq={new_seq}")
    return new_seq

def generate_linking_id_with_seq(employee_data, seq):
    """
    Generates a linking_id using the given sequence.
    Format: EMP-<company_num>-<work_area_num>-<6-digit sequence>
    """
    company_id = employee_data.get("company_id", "")
    work_area_id = employee_data.get("work_area_id", "")
    company_num = company_id.split("-")[-1] if "-" in company_id else "0000"
    work_area_num = work_area_id.split("-")[-1] if "-" in work_area_id else "0000"
    linking_id = f"EMP-{company_num}-{work_area_num}-{seq:06d}"
    logger.debug(f"Generated linking_id: {linking_id}")
    return linking_id

def generate_payroll_id_with_seq(employee_data, seq):
    """
    Generates a payroll_id using the given sequence.
    Format: D<area_code>-<6-digit sequence>
    """
    area_name = employee_data.get("work_area_name", "").lower()
    area_code_mapping = {
        "admin": "A",
        "bar": "B",
        "cleaners": "C",
        "functions": "F",
        "guest services": "G",
        "house keeping": "H",
        "kitchen": "K",
        "maintenance": "M",
        "operations": "O",
        "restaurant": "R",
        "store room": "S",
        "venue": "V"
    }
    area_code = area_code_mapping.get(area_name, "X")
    payroll_prefix = f"D{area_code}"
    payroll_id = f"{payroll_prefix}-{seq:06d}"
    logger.debug(f"Generated payroll_id: {payroll_id}")
    return payroll_id
