"""
role_aliases.py
---------------
This module maps common role aliases to canonical role names.
"""

ROLE_ALIAS_MAPPING = {
    "waitress": "waiter / waitress",
    "waiter": "waiter / waitress",
    "head bartender": "bar supervisor",
    "lead bartender": "bar supervisor",
    "chef": "chef",
    "exec chef": "executive chef",
    "exec sous": "execuitve sous chef",
    "cdc": "chef de cuisine",  
    "cdp": "chef de partie",
    "demi chef": "demi chef de partie",  
    "kitchen hand": "kitchen hand",
    "kp": "kitchen hand",
    "kitchen porter": "kitchen hand",
    "line cook": "cook",
    "front of house": "foh",
    "foh staff": "foh",
    "host": "host / hostess",
    "hostess": "host / hostess",
    "bell boy": "concierge",
    "bell person": "concierge",
}

def get_canonical_role(role_name):
    """
    Returns the canonical role name for a given alias.
    If no alias is found, returns the lowercased role_name.
    """
    return ROLE_ALIAS_MAPPING.get(role_name.lower().strip(), role_name.lower().strip())

if __name__ == "__main__":
    test_roles = ["Waitress", "Bartender", "Chef", "Operations Manager", "Host"]
    for role in test_roles:
        print(f"{role} -> {get_canonical_role(role)}")
