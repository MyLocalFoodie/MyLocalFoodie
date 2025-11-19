"""
helper.py
---------
This module provides the role mappings for each department based on your
previous JSON definitions (adm_roles_v1.json, boh_roles_v1.json, foh_roles_v1.json,
gsh_roles_v1.json). These mappings are loaded into a single dictionary for use
by other parts of the application.
"""

def load_role_mappings():
    """
    Returns a dictionary containing role mappings for each department.
    The keys in the returned dictionary correspond to:
      - "admin_roles"
      - "boh_roles"
      - "foh_roles"
      - "gsh_roles"
    Each value is a dictionary mapping management categories to a list of roles.
    """
    admin_roles = {
        "Executive Management": [
            {"role": "Chief Executive Officer (CEO)", "role_id": "ADM-EXE-101"},
            {"role": "Chief Financial Officer (CFO)", "role_id": "ADM-EXE-102"},
            {"role": "Chief Operating Officer (COO)", "role_id": "ADM-EXE-103"},
            {"role": "Chief Information Officer (CIO)", "role_id": "ADM-EXE-104"},
            {"role": "Director of Administration", "role_id": "ADM-EXE-105"}
        ],
        "Senior Management": [
            {"role": "Finance Director", "role_id": "ADM-SRM-101"},
            {"role": "Operations Director", "role_id": "ADM-SRM-102"},
            {"role": "Front Office Director", "role_id": "ADM-SRM-103"},
            {"role": "HR Director", "role_id": "ADM-SRM-104"},
            {"role": "IT Director", "role_id": "ADM-SRM-105"}
        ],
        "Management": [
            {"role": "Finance Manager", "role_id": "ADM-MGT-101"},
            {"role": "Front Office Manager", "role_id": "ADM-MGT-102"},
            {"role": "Back Office Manager", "role_id": "ADM-MGT-103"},
            {"role": "Revenue Manager", "role_id": "ADM-MGT-104"},
            {"role": "Night Audit Manager", "role_id": "ADM-MGT-105"},
            {"role": "HR Manager", "role_id": "ADM-MGT-106"},
            {"role": "IT Manager", "role_id": "ADM-MGT-107"},
            {"role": "Administrative Manager", "role_id": "ADM-MGT-108"}
        ],
        "Dept Manager": [
            {"role": "Finance Supervisor", "role_id": "ADM-DPM-101"},
            {"role": "Front Desk Supervisor", "role_id": "ADM-DPM-102"},
            {"role": "Back Office Supervisor", "role_id": "ADM-DPM-103"},
            {"role": "Guest Services Supervisor", "role_id": "ADM-DPM-104"},
            {"role": "Night Auditor", "role_id": "ADM-DPM-105"},
            {"role": "HR Supervisor", "role_id": "ADM-DPM-106"},
            {"role": "IT Supervisor", "role_id": "ADM-DPM-107"},
            {"role": "Payroll Supervisor", "role_id": "ADM-DPM-108"}
        ],
        "Sub-Dept Manager": [
            {"role": "Accounts Payable Clerk", "role_id": "ADM-SDM-101"},
            {"role": "Accounts Receivable Clerk", "role_id": "ADM-SDM-102"},
            {"role": "Front Desk Assistant Manager", "role_id": "ADM-SDM-103"},
            {"role": "HR Assistant Manager", "role_id": "ADM-SDM-104"},
            {"role": "IT Support Manager", "role_id": "ADM-SDM-105"},
            {"role": "Guest Relations Supervisor", "role_id": "ADM-SDM-106"}
        ],
        "Employee": [
            {"role": "Accountant", "role_id": "ADM-EMP-101"},
            {"role": "Accounts Payable Specialist", "role_id": "ADM-EMP-102"},
            {"role": "Accounts Receivable Specialist", "role_id": "ADM-EMP-103"},
            {"role": "Payroll Administrator", "role_id": "ADM-EMP-104"},
            {"role": "Night Auditor", "role_id": "ADM-EMP-105"},
            {"role": "Front Desk Agent", "role_id": "ADM-EMP-106"},
            {"role": "Receptionist", "role_id": "ADM-EMP-107"},
            {"role": "Guest Service Agent", "role_id": "ADM-EMP-108"},
            {"role": "Concierge Assistant", "role_id": "ADM-EMP-109"},
            {"role": "Administrative Assistant", "role_id": "ADM-EMP-110"},
            {"role": "Data Entry Clerk", "role_id": "ADM-EMP-111"},
            {"role": "HR Assistant", "role_id": "ADM-EMP-112"},
            {"role": "IT Support Technician", "role_id": "ADM-EMP-113"},
            {"role": "File Clerk", "role_id": "ADM-EMP-114"},
            {"role": "Customer Service Representative", "role_id": "ADM-EMP-115"},
            {"role": "Operations Assistant", "role_id": "ADM-EMP-116"}
        ]
    }

    boh_roles = {
        "Executive Management": [
            {"role": "Group / Corporate Executive Chef", "role_id": "BOH-EXE-201"},
            {"role": "Executive Chef", "role_id": "BOH-EXE-202"},
            {"role": "Executive Sous Chef", "role_id": "BOH-EXE-203"},
            {"role": "Executive Sous Chef Banquets", "role_id": "BOH-EXE-204"},
            {"role": "Chef de Cuisine Banquets", "role_id": "BOH-EXE-205"},
            {"role": "Chef de Cuisine", "role_id": "BOH-EXE-206"},
            {"role": "Head Chef", "role_id": "BOH-EXE-207"}
        ],
        "Senior Management": [
            {"role": "Senior Sous Chef", "role_id": "BOH-SRM-201"},
            {"role": "Sous Chef", "role_id": "BOH-SRM-202"}
        ],
        "Management": [
            {"role": "Junior Sous Chef", "role_id": "BOH-MGT-201"}
        ],
        "Dept Manager": [
            {"role": "Chef de Partie", "role_id": "BOH-DPM-201"},
            {"role": "Butcher", "role_id": "BOH-DPM-202"},
            {"role": "Boulanger (Baker)", "role_id": "BOH-DPM-203"},
            {"role": "Patissier (Pastry Chef)", "role_id": "BOH-DPM-204"},
            {"role": "Banquet Chef", "role_id": "BOH-DPM-205"},
            {"role": "Banquet Sous Chef", "role_id": "BOH-DPM-206"},
            {"role": "Banquet Chef de Partie", "role_id": "BOH-DPM-207"},
            {"role": "Off-Site / Catering Chef", "role_id": "BOH-DPM-208"}
        ],
        "Sub-Dept Manager": [
            {"role": "Demi Chef de Partie", "role_id": "BOH-SDM-201"}
        ],
        "Employee": [
            {"role": "Commis Chef", "role_id": "BOH-EMP-201"},
            {"role": "Apprentice Chef", "role_id": "BOH-EMP-202"},
            {"role": "Demi Chef de Partie", "role_id": "BOH-EMP-203"},
            {"role": "Saucier (Sauce Chef)", "role_id": "BOH-EMP-204"},
            {"role": "Poissonnier (Fish Chef)", "role_id": "BOH-EMP-205"},
            {"role": "Rotisseur (Roast Chef)", "role_id": "BOH-EMP-206"},
            {"role": "Grill Chef", "role_id": "BOH-EMP-207"},
            {"role": "Fry Chef", "role_id": "BOH-EMP-208"},
            {"role": "Entremetier (Vegetable Chef)", "role_id": "BOH-EMP-209"},
            {"role": "Garde Manger (Cold Station Chef)", "role_id": "BOH-EMP-210"},
            {"role": "Glacier", "role_id": "BOH-EMP-211"},
            {"role": "Decorateur", "role_id": "BOH-EMP-212"},
            {"role": "Tournant (Relief Cook)", "role_id": "BOH-EMP-213"},
            {"role": "Butcher", "role_id": "BOH-EMP-214"}
        ]
    }

    foh_roles = {
        "Executive Management": [
            {"role": "General Manager", "role_id": "FOH-EXE-301"},
            {"role": "Operations Manager", "role_id": "FOH-EXE-302"},
            {"role": "Director of Operations", "role_id": "FOH-EXE-303"},
            {"role": "Hotel Manager", "role_id": "FOH-EXE-304"},
            {"role": "Director of Guest Services", "role_id": "FOH-EXE-305"},
            {"role": "Director of Food and Beverage", "role_id": "FOH-EXE-306"}
        ],
        "Senior Management": [
            {"role": "Assistant General Manager", "role_id": "FOH-SRM-301"},
            {"role": "F&B Manager", "role_id": "FOH-SRM-302"},
            {"role": "Restaurant Manager", "role_id": "FOH-SRM-303"},
            {"role": "Banquet Manager", "role_id": "FOH-SRM-304"},
            {"role": "Hotel Services Manager", "role_id": "FOH-SRM-305"}
        ],
        "Management": [
            {"role": "Front of House Manager", "role_id": "FOH-MGT-301"},
            {"role": "Guest Relations Manager", "role_id": "FOH-MGT-302"},
            {"role": "Bar Manager", "role_id": "FOH-MGT-303"},
            {"role": "Restaurant Manager", "role_id": "FOH-MGT-304"}
        ],
        "Dept Manager": [
            {"role": "Floor Supervisor", "role_id": "FOH-DPM-301"},
            {"role": "Bar Supervisor", "role_id": "FOH-DPM-302"},
            {"role": "Sommelier", "role_id": "FOH-DPM-303"},
            {"role": "Host / Hostess Supervisor", "role_id": "FOH-DPM-304"},
            {"role": "Banquet Supervisor", "role_id": "FOH-DPM-305"},
            {"role": "Concierge", "role_id": "FOH-DPM-306"},
            {"role": "Restaurant Supervisor", "role_id": "FOH-DPM-307"}
        ],
        "Sub-Dept Manager": [
            {"role": "Senior Waiter", "role_id": "FOH-SDM-301"},
            {"role": "Senior Waitress", "role_id": "FOH-SDM-302"},
            {"role": "Lead Bartender", "role_id": "FOH-SDM-303"},
            {"role": "Lead Host / Hostess", "role_id": "FOH-SDM-304"},
            {"role": "Lead Concierge", "role_id": "FOH-SDM-305"}
        ],
        "Employee": [
            { "role": "Waiter", "role_id": "FOH-EMP-301" },
            { "role": "Waitress", "role_id": "FOH-EMP-302" },
            { "role": "Busser", "role_id": "FOH-EMP-303" },
            { "role": "Bartender", "role_id": "FOH-EMP-304" },
            { "role": "Barback", "role_id": "FOH-EMP-305" },
            { "role": "Host / Hostess", "role_id": "FOH-EMP-306" },
            { "role": "Concierge Assistant", "role_id": "FOH-EMP-307" },
            { "role": "Room Service Attendant", "role_id": "FOH-EMP-308" },
            { "role": "Banquet Server", "role_id": "FOH-EMP-309" },
            { "role": "Food Runner", "role_id": "FOH-EMP-310" },
            { "role": "Valet", "role_id": "FOH-EMP-311" }
        ]
    }

    gsh_roles = {
        "Executive Management": [
            {"role": "Director of Operations", "role_id": "GSH-EXE-401"},
            {"role": "Director of Guest Services", "role_id": "GSH-EXE-402"},
            {"role": "Director of Housekeeping", "role_id": "GSH-EXE-403"},
            {"role": "Director of Maintenance", "role_id": "GSH-EXE-404"},
            {"role": "Hotel Manager", "role_id": "GSH-EXE-405"}
        ],
        "Senior Management": [
            {"role": "Assistant Hotel Manager", "role_id": "GSH-SRM-401"},
            {"role": "Guest Services Manager", "role_id": "GSH-SRM-402"},
            {"role": "Housekeeping Manager", "role_id": "GSH-SRM-403"},
            {"role": "Maintenance Manager", "role_id": "GSH-SRM-404"},
            {"role": "Operations Manager", "role_id": "GSH-SRM-405"}
        ],
        "Management": [
            {"role": "Guest Relations Manager", "role_id": "GSH-MGT-401"},
            {"role": "Front Desk Manager", "role_id": "GSH-MGT-402"},
            {"role": "Housekeeping Supervisor", "role_id": "GSH-MGT-403"},
            {"role": "Maintenance Supervisor", "role_id": "GSH-MGT-404"},
            {"role": "Laundry Manager", "role_id": "GSH-MGT-405"},
            {"role": "Reservations Manager", "role_id": "GSH-MGT-406"}
        ],
        "Dept Manager": [
            {"role": "Concierge", "role_id": "GSH-DPM-401"},
            {"role": "Guest Service Supervisor", "role_id": "GSH-DPM-402"},
            {"role": "Bell Captain", "role_id": "GSH-DPM-403"},
            {"role": "Night Manager", "role_id": "GSH-DPM-404"},
            {"role": "Front Desk Supervisor", "role_id": "GSH-DPM-405"},
            {"role": "Housekeeping Supervisor", "role_id": "GSH-DPM-406"},
            {"role": "Room Attendant Supervisor", "role_id": "GSH-DPM-407"},
            {"role": "Laundry Supervisor", "role_id": "GSH-DPM-408"},
            {"role": "Maintenance Supervisor", "role_id": "GSH-DPM-409"},
            {"role": "HVAC Technician", "role_id": "GSH-DPM-410"},
            {"role": "Electrician", "role_id": "GSH-DPM-411"}
        ],
        "Sub-Dept Manager": [
            {"role": "Senior Front Desk Agent", "role_id": "GSH-SDM-401"},
            {"role": "Senior Concierge", "role_id": "GSH-SDM-402"},
            {"role": "Housekeeping Coordinator", "role_id": "GSH-SDM-403"},
            {"role": "Maintenance Technician", "role_id": "GSH-SDM-404"},
            {"role": "Guest Services Supervisor", "role_id": "GSH-SDM-405"},
            {"role": "Bellman Supervisor", "role_id": "GSH-SDM-406"}
        ],
        "Employee": [
            {"role": "Front Desk Agent", "role_id": "GSH-EMP-401"},
            {"role": "Concierge Assistant", "role_id": "GSH-EMP-402"},
            {"role": "Bellman", "role_id": "GSH-EMP-403"},
            {"role": "Housekeeper", "role_id": "GSH-EMP-404"},
            {"role": "Room Attendant", "role_id": "GSH-EMP-405"},
            {"role": "Laundry Attendant", "role_id": "GSH-EMP-406"},
            {"role": "Maintenance Worker", "role_id": "GSH-EMP-407"},
            {"role": "HVAC Technician Assistant", "role_id": "GSH-EMP-408"},
            {"role": "Electrician Assistant", "role_id": "GSH-EMP-409"},
            {"role": "Guest Service Representative", "role_id": "GSH-EMP-410"},
            {"role": "Pool Attendant", "role_id": "GSH-EMP-411"},
            {"role": "Public Area Attendant", "role_id": "GSH-EMP-412"},
            {"role": "Shuttle Driver", "role_id": "GSH-EMP-413"},
            {"role": "Valet", "role_id": "GSH-EMP-414"},
            {"role": "Security Officer", "role_id": "GSH-EMP-415"}
        ]
    }

    ROLE_MAPPINGS = {
        "admin_roles": admin_roles,
        "boh_roles": boh_roles,
        "foh_roles": foh_roles,
        "gsh_roles": gsh_roles
    }
    return ROLE_MAPPINGS

if __name__ == "__main__":
    mappings = load_role_mappings()
    from pprint import pprint
    pprint(mappings)
