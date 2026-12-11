"""
Realistic supplier company names organized by supplier type.
"""
import random

SUPPLIER_COMPANY_NAMES = {
    "Manufacturer": [
        "Acme Manufacturing Co", "Industrial Solutions Inc", "Precision Components Ltd",
        "Global Manufacturing Corp", "Advanced Production Systems", "Quality Manufacturing Group",
        "Elite Manufacturing Solutions", "Premier Manufacturing Co", "Innovation Manufacturing",
        "Standard Manufacturing Inc", "Reliable Manufacturing Corp", "Modern Manufacturing Systems",
        "United Manufacturing Co", "National Manufacturing Group", "Continental Manufacturing",
        "Pacific Manufacturing Inc", "Atlantic Manufacturing Corp", "Midwest Manufacturing Co",
        "Southern Manufacturing Group", "Northern Manufacturing Systems", "Eastern Manufacturing",
        "Western Manufacturing Corp", "Central Manufacturing Co", "Coastal Manufacturing Inc"
    ],
    "Distributor": [
        "Office Depot Business Solutions", "Staples Business Advantage", "CDW Corporation",
        "Grainger Industrial Supply", "Fastenal Company", "W.W. Grainger Inc",
        "Motion Industries", "Applied Industrial Technologies", "MSC Industrial Supply",
        "HD Supply", "WESCO Distribution", "Anixter International",
        "Graybar Electric", "Rexel USA", "Sonepar North America",
        "Border States Electric", "Crescent Electric Supply", "Summit Electric Supply",
        "City Electric Supply", "Rexel Holdings", "Independent Electric Supply",
        "Allied Electronics", "Digi-Key Electronics", "Mouser Electronics",
        "Newark Electronics", "Arrow Electronics", "Avnet Inc"
    ],
    "Service Provider": [
        "IBM Global Services", "Accenture", "Deloitte Consulting",
        "PricewaterhouseCoopers", "Ernst & Young", "KPMG",
        "McKinsey & Company", "Boston Consulting Group", "Bain & Company",
        "Capgemini", "Cognizant Technology Solutions", "Infosys",
        "Wipro Technologies", "Tata Consultancy Services", "HCL Technologies",
        "DXC Technology", "Atos", "NTT Data",
        "CGI Group", "Tech Mahindra", "LTI (Larsen & Toubro Infotech)"
    ],
    "Retailer": [
        "Amazon Business", "Walmart Business", "Target Business Solutions",
        "Costco Business Center", "Sam's Club Business", "BJ's Wholesale Club",
        "Home Depot Pro", "Lowe's Business", "Menards",
        "Best Buy Business", "OfficeMax", "Office Depot",
        "Staples", "B&H Photo Video", "Newegg Business"
    ]
}

# Extended list for generating 10,000 suppliers
ALL_SUPPLIER_NAMES = []

# Add all names from each category
for category, names in SUPPLIER_COMPANY_NAMES.items():
    ALL_SUPPLIER_NAMES.extend(names)

# Add variations and additional realistic names
ADDITIONAL_SUPPLIER_NAMES = [
    # Office & Workplace suppliers
    "Herman Miller", "Steelcase", "Haworth", "Knoll", "Teknion",
    "3M Company", "Avery Dennison", "Brother International", "Canon USA",
    "HP Inc", "Epson America", "Xerox Corporation", "Ricoh USA",
    
    # IT & Electronics suppliers
    "Dell Technologies", "HP Enterprise", "Lenovo", "Apple Inc",
    "Microsoft Corporation", "Cisco Systems", "Juniper Networks", "Aruba Networks",
    "VMware", "Oracle Corporation", "Red Hat", "SAP America",
    
    # Industrial suppliers
    "Caterpillar Inc", "John Deere", "Komatsu", "Volvo Construction Equipment",
    "Lincoln Electric", "Miller Electric", "ESAB", "Hypertherm",
    "3M Industrial", "Honeywell Safety", "MSA Safety", "Ansell",
    
    # Facilities suppliers
    "Johnson Controls", "Carrier Corporation", "Trane Technologies", "Lennox International",
    "Honeywell Building Solutions", "Schneider Electric", "Siemens Building Technologies",
    "United Technologies", "Emerson Electric", "Ingersoll Rand",
    
    # Logistics suppliers
    "FedEx", "UPS", "DHL", "XPO Logistics", "CH Robinson",
    "Ryder System", "Penske Truck Leasing", "U-Haul", "Budget Truck Rental",
    
    # Healthcare suppliers
    "Medtronic", "Johnson & Johnson", "GE Healthcare", "Philips Healthcare",
    "Siemens Healthineers", "Baxter International", "Becton Dickinson", "Abbott Laboratories",
    
    # Energy suppliers
    "First Solar", "SunPower Corporation", "Tesla Energy", "Enphase Energy",
    "Schneider Electric", "ABB", "Siemens Energy", "General Electric",
    
    # Generic business names (to fill to 10k)
    "Premier Supply Co", "Elite Distributors", "Global Solutions Inc", "Advanced Systems Corp",
    "Quality Products Ltd", "Reliable Services Group", "Innovation Partners", "Strategic Solutions",
    "Professional Supply Chain", "Enterprise Distributors", "Modern Solutions Inc", "Premium Suppliers",
    "Efficient Supply Co", "Smart Distribution", "Value Partners", "Excellence Supply",
    "Superior Products Co", "Top Quality Suppliers", "Best Value Distributors", "Prime Suppliers Inc"
] * 400  # Multiply to get enough names

ALL_SUPPLIER_NAMES.extend(ADDITIONAL_SUPPLIER_NAMES)

# Ensure we have at least 10,000 unique names
while len(ALL_SUPPLIER_NAMES) < 10000:
    # Generate variations
    base_names = SUPPLIER_COMPANY_NAMES["Manufacturer"][:20] + SUPPLIER_COMPANY_NAMES["Distributor"][:20]
    for base in base_names:
        variations = [
            f"{base}",
            f"{base} {random.choice(['Inc', 'LLC', 'Ltd', 'Corp', 'Co', 'Group'])}",
            f"{base} {random.choice(['North', 'South', 'East', 'West', 'Central'])}",
            f"{base} {random.choice(['International', 'Global', 'National', 'Regional'])}"
        ]
        ALL_SUPPLIER_NAMES.extend(variations)
        if len(ALL_SUPPLIER_NAMES) >= 10000:
            break

# Trim to exactly 10,000
ALL_SUPPLIER_NAMES = ALL_SUPPLIER_NAMES[:10000]

def get_supplier_name(index: int) -> str:
    """Get a supplier name by index."""
    if index < len(ALL_SUPPLIER_NAMES):
        return ALL_SUPPLIER_NAMES[index]
    return f"Supplier {index + 1}"

def get_supplier_type_for_category(category_name: str) -> str:
    """Get appropriate supplier type for a category."""
    category_lower = category_name.lower()
    
    if "office" in category_lower or "workplace" in category_lower:
        return random.choice(["Distributor", "Retailer"])
    elif "it" in category_lower or "electronics" in category_lower:
        return random.choice(["Manufacturer", "Distributor"])
    elif "industrial" in category_lower or "manufacturing" in category_lower:
        return random.choice(["Manufacturer", "Distributor"])
    elif "services" in category_lower or "operations" in category_lower:
        return "Service Provider"
    else:
        return random.choice(["Manufacturer", "Distributor", "Service Provider", "Retailer"])

