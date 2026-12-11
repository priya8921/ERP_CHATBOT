"""
Category structure definition with hierarchical organization.
Contains all parent categories and subcategory generation logic.
"""
from typing import List, Dict, Tuple
import uuid

# Parent category groups with their subcategories
# Reduced to ~100 categories total, with software/AI categories removed
CATEGORY_STRUCTURE = {
    "Office & Workplace": {
        "subcategories": {
            "Office Supplies": ["Writing Instruments", "Paper Products"],
            "Furniture": ["Office Chairs", "Desks"],
            "Storage & Filing Systems": ["File Cabinets", "Storage Boxes"]
        }
    },
    "IT & Electronics": {
        "subcategories": {
            "Laptops & Computers": ["Business Laptops", "Desktop Computers"],
            "Mobile Phones & Accessories": ["Smartphones", "Tablets"],
            "Computer Accessories": ["Keyboards", "Mice"]
        }
    },
    "Industrial & Manufacturing": {
        "subcategories": {
            "Machinery & Equipment": ["CNC Machines", "Assembly Equipment"],
            "Industrial Tools": ["Power Tools", "Hand Tools"],
            "Raw Materials": ["Metals", "Plastics"],
            "Safety Equipment & PPE": ["Hard Hats", "Safety Glasses"]
        }
    },
    "Facilities & Infrastructure": {
        "subcategories": {
            "Construction Materials": ["Concrete", "Steel"],
            "Building Maintenance Supplies": ["Paint", "Hardware"],
            "HVAC Systems": ["Air Conditioners", "Heaters"],
            "Fire Safety Equipment": ["Fire Extinguishers", "Smoke Detectors"]
        }
    },
    "Logistics & Transportation": {
        "subcategories": {
            "Vehicles & Fleet Equipment": ["Trucks", "Vans"],
            "Spare Parts": ["Engine Parts", "Tires"],
            "Warehousing Equipment": ["Shelving", "Racking Systems"]
        }
    },
    "Healthcare & Medical": {
        "subcategories": {
            "Medical Equipment": ["Patient Monitors", "Defibrillators"],
            "Hospital Furniture": ["Hospital Beds", "Medical Carts"],
            "Medical Consumables": ["Syringes", "Bandages"],
            "Laboratory Equipment": ["Microscopes", "Centrifuges"]
        }
    },
    "Retail & Consumer": {
        "subcategories": {
            "Apparel & Uniforms": ["Work Uniforms", "Safety Vests"],
            "Home Appliances": ["Refrigerators", "Washing Machines"],
            "Food & Beverages": ["Snacks", "Beverages"]
        }
    },
    "Services & Operations": {
        "subcategories": {
            "Professional Services": ["Legal Services", "Accounting Services"],
            "Marketing & Advertising Services": ["Digital Marketing", "Print Advertising"],
            "HR & Recruitment Services": ["Recruitment", "Training"]
        }
    },
    "Energy & Environment": {
        "subcategories": {
            "Renewable Energy Equipment": ["Solar Panels", "Wind Turbines"],
            "Power Generation Equipment": ["Generators", "Turbines"],
            "Pollution Control Equipment": ["Air Filters", "Scrubbers"]
        }
    }
}

def get_all_parent_categories() -> List[str]:
    """Get list of all parent category names."""
    return list(CATEGORY_STRUCTURE.keys())

def get_subcategories_for_parent(parent_name: str) -> Dict[str, List[str]]:
    """Get subcategories for a parent category."""
    return CATEGORY_STRUCTURE.get(parent_name, {}).get("subcategories", {})

def generate_category_hierarchy() -> List[Tuple[str, str, str, str, str]]:
    """
    Generate complete category hierarchy.
    
    Returns:
        List of tuples: (category_id, category_code, category_name, parent_category_id, description)
    """
    categories = []
    parent_ids = {}
    
    # First pass: Create parent categories
    for parent_name in get_all_parent_categories():
        parent_id = str(uuid.uuid4())
        parent_ids[parent_name] = parent_id
        
        # Generate category code (e.g., "OFF-001" for Office & Workplace)
        prefix = get_category_prefix(parent_name)
        category_code = f"{prefix}-000"
        
        categories.append((
            parent_id,
            category_code,
            parent_name,
            None,  # No parent
            f"Parent category for {parent_name} products and services"
        ))
    
    # Second pass: Create subcategories under each parent
    for parent_name, parent_id in parent_ids.items():
        subcategories = get_subcategories_for_parent(parent_name)
        prefix = get_category_prefix(parent_name)
        
        subcat_index = 1
        for subcat_name, sub_subcategories in subcategories.items():
            subcat_id = str(uuid.uuid4())
            category_code = f"{prefix}-{subcat_index:03d}"
            
            categories.append((
                subcat_id,
                category_code,
                subcat_name,
                parent_id,  # Parent is the main category
                f"{subcat_name} under {parent_name}"
            ))
            
            # Third pass: Create sub-subcategories
            sub_subcat_index = 1
            for sub_subcat_name in sub_subcategories:
                sub_subcat_id = str(uuid.uuid4())
                sub_category_code = f"{category_code}-{sub_subcat_index:02d}"
                
                categories.append((
                    sub_subcat_id,
                    sub_category_code,
                    sub_subcat_name,
                    subcat_id,  # Parent is the subcategory
                    f"{sub_subcat_name} under {subcat_name}"
                ))
                sub_subcat_index += 1
            
            subcat_index += 1
    
    return categories

def get_category_prefix(category_name: str) -> str:
    """Generate a prefix code for a category name."""
    # Map category names to prefixes
    prefix_map = {
        "Office & Workplace": "OFF",
        "IT & Electronics": "IT",
        "Industrial & Manufacturing": "IND",
        "Facilities & Infrastructure": "FAC",
        "Logistics & Transportation": "LOG",
        "Healthcare & Medical": "MED",
        "Retail & Consumer": "RET",
        "Services & Operations": "SRV",
        "Energy & Environment": "ENV"
    }
    
    # Try exact match first
    if category_name in prefix_map:
        return prefix_map[category_name]
    
    # Generate from first letters of words
    words = category_name.split()
    if len(words) >= 2:
        return "".join([w[0].upper() for w in words[:2]])
    elif len(words) == 1:
        return words[0][:3].upper()
    else:
        return "CAT"

def get_total_category_count() -> int:
    """Get total number of categories that will be created."""
    total = 0
    for parent_name in get_all_parent_categories():
        total += 1  # Parent category
        subcategories = get_subcategories_for_parent(parent_name)
        for subcat_name, sub_subcategories in subcategories.items():
            total += 1  # Subcategory
            total += len(sub_subcategories)  # Sub-subcategories
    return total

if __name__ == "__main__":
    # Test the structure
    categories = generate_category_hierarchy()
    print(f"Total categories to be created: {len(categories)}")
    print(f"\nFirst 10 categories:")
    for cat in categories[:10]:
        print(f"  {cat[1]}: {cat[2]} (Parent: {cat[3] or 'None'})")

