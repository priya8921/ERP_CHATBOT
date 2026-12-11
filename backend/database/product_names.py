"""
Realistic product names organized by category.
Used for generating meaningful product data.
"""
from typing import Dict, List

# Product names organized by parent category and subcategory
PRODUCT_NAMES_BY_CATEGORY = {
    "Office & Workplace": {
        "Office Supplies": [
            "Ballpoint Pens (Pack of 12)", "Gel Pens (Pack of 10)", "Mechanical Pencils",
            "Highlighters (4-Color Set)", "Stapler Heavy Duty", "Staple Remover",
            "Paper Clips (Box of 1000)", "Binder Clips (Assorted Sizes)", "Rubber Bands (1 lb)",
            "Desk Organizer Set", "Pen Holder", "Desk Tray", "Letter Opener", "Scissors"
        ],
        "Stationery": [
            "Spiral Notebook (College Ruled)", "Legal Pad (Yellow)", "Sticky Notes (3x3)",
            "File Folders (Letter Size)", "Hanging File Folders", "3-Ring Binder (1 inch)",
            "Tab Dividers (5-Tab Set)", "Sheet Protectors (100 pack)", "Index Cards (3x5)",
            "Mailing Labels", "Address Labels", "File Labels", "Folder Labels"
        ],
        "Printers & Scanners": [
            "HP LaserJet Pro M404dn", "Canon imageCLASS MF445dw", "Brother MFC-L3750CDW",
            "Epson WorkForce Pro WF-3820", "Xerox VersaLink B405", "HP ScanJet Pro 2500",
            "Canon CanoScan LiDE 400", "Fujitsu ScanSnap iX1500", "Epson ES-400"
        ],
        "Paper & Printing Materials": [
            "Copy Paper (20 lb, 8.5x11)", "Photo Paper (Glossy)", "Envelopes (10 Size)",
            "Shipping Labels (4x6)", "Cardstock (White)", "Colored Paper (Assorted)",
            "Toner Cartridge (Black)", "Ink Cartridge (Color)", "Printer Paper (Legal Size)"
        ],
        "Furniture": [
            "Herman Miller Aeron Chair", "Steelcase Leap Chair", "IKEA Markus Office Chair",
            "Standing Desk (Adjustable)", "L-Shaped Desk", "Executive Desk (Wood)",
            "Filing Cabinet (2-Drawer)", "Lateral File Cabinet", "Bookcase (5-Shelf)",
            "Conference Table (8-Person)", "Reception Desk", "Workstation Desk"
        ],
        "Storage & Filing Systems": [
            "File Cabinet (4-Drawer)", "Mobile File Cart", "Storage Box (Clear)",
            "Archive Box (Bankers Box)", "Shelving Unit (5-Tier)", "Storage Bins (Set of 6)",
            "Hanging File System", "Document Storage Box", "File Organizer Tray"
        ],
        "Cleaning & Janitorial Supplies": [
            "All-Purpose Cleaner (Gallon)", "Glass Cleaner", "Disinfectant Wipes",
            "Paper Towels (12-Pack)", "Trash Bags (45 Gallon)", "Mop & Bucket Set",
            "Vacuum Cleaner (Commercial)", "Dustpan & Brush", "Microfiber Cloths (Pack of 12)"
        ],
        "Breakroom & Pantry Supplies": [
            "Coffee Maker (12-Cup)", "K-Cup Coffee Pods (Variety Pack)", "Tea Bags (Assorted)",
            "Disposable Cups (Hot)", "Paper Plates (100 count)", "Plastic Utensils (100 count)",
            "Water Cooler (5-Gallon)", "Refrigerator (Compact)", "Microwave Oven"
        ],
        "Lighting & Electrical Fixtures": [
            "LED Desk Lamp", "Overhead LED Light (4ft)", "Emergency Exit Light",
            "Task Light (Adjustable)", "Floor Lamp", "Ceiling Light Fixture",
            "Power Strip (8-Outlet)", "Extension Cord (25ft)", "USB Wall Charger"
        ],
        "Security & Surveillance Equipment": [
            "Security Camera (Indoor)", "Security Camera (Outdoor)", "DVR System (8-Channel)",
            "Access Control Card Reader", "Keypad Entry System", "Security Alarm System",
            "Fire Safe (2 Cubic Feet)", "Lock Box", "Security Monitor (32 inch)"
        ]
    },
    "IT & Electronics": {
        "Laptops & Computers": [
            "Dell Latitude 7420 Laptop", "HP EliteBook 840 G8", "Lenovo ThinkPad X1 Carbon",
            "Apple MacBook Pro 16-inch", "Dell OptiPlex 7090 Desktop", "HP ProDesk 600 G6",
            "Apple iMac 24-inch", "Lenovo ThinkCentre M90", "Dell Precision Workstation"
        ],
        "Servers & Networking Equipment": [
            "Dell PowerEdge R740 Server", "HP ProLiant DL380 Gen10", "Cisco Catalyst Switch",
            "Netgear ProSafe Switch (24-Port)", "Ubiquiti UniFi Access Point", "Fortinet Firewall",
            "Network Rack (42U)", "Patch Panel (24-Port)", "Network Cable (Cat6, 1000ft)"
        ],
        "Mobile Phones & Accessories": [
            "iPhone 14 Pro (128GB)", "Samsung Galaxy S23", "Google Pixel 7",
            "Phone Case (Protective)", "Screen Protector (Tempered Glass)", "Wireless Charger",
            "USB-C Cable (6ft)", "Phone Stand", "Bluetooth Earbuds"
        ],
        "Computer Accessories": [
            "Logitech MX Master 3 Mouse", "Mechanical Keyboard (RGB)", "Dual Monitor Stand",
            "Webcam (1080p)", "USB-C Hub (7-Port)", "External Monitor (27 inch, 4K)",
            "Laptop Stand (Adjustable)", "Mouse Pad (Large)", "Keyboard Wrist Rest"
        ],
        "Software Licenses": [
            "Microsoft Office 365 (Business)", "Windows 11 Pro License", "Adobe Creative Cloud",
            "Antivirus Software (1-Year)", "Project Management Software", "Accounting Software License",
            "CAD Software License", "Video Conferencing License", "Cloud Storage (1TB)"
        ],
        "Cloud Services": [
            "AWS Cloud Storage (1TB)", "Microsoft Azure Subscription", "Google Workspace (Business)",
            "Backup Service (Monthly)", "SaaS Application License", "Cloud Infrastructure (Monthly)",
            "Data Backup Service", "Cloud Database Service", "CDN Service"
        ],
        "Data Storage Devices": [
            "External Hard Drive (2TB)", "SSD External Drive (1TB)", "USB Flash Drive (128GB)",
            "Network Attached Storage (4TB)", "SD Card (256GB)", "External SSD (500GB)",
            "Thunderbolt Drive (1TB)", "Portable Hard Drive (1TB)"
        ],
        "IT Peripherals": [
            "Wireless Printer", "Document Scanner", "Projector (HD)", "Conference Speakerphone",
            "USB Headset (Noise Cancelling)", "Bluetooth Speaker", "Document Camera",
            "Barcode Scanner", "RFID Reader"
        ],
        "UPS & Power Backup": [
            "APC UPS (1500VA)", "CyberPower UPS (1000VA)", "Battery Backup (600VA)",
            "Power Strip with Surge Protection", "Uninterruptible Power Supply (2200VA)",
            "UPS Battery Replacement", "Power Distribution Unit (PDU)", "Voltage Regulator"
        ],
        "Electronic Components": [
            "HDMI Cable (6ft)", "Ethernet Cable (Cat6, 25ft)", "USB-C to HDMI Adapter",
            "Circuit Board (Custom)", "Battery Pack (Rechargeable)", "Power Adapter (Universal)",
            "Cable Management System", "Cable Tester", "Crimping Tool"
        ],
        "IoT Devices": [
            "Smart Temperature Sensor", "Motion Sensor", "Smart Door Lock", "IoT Gateway",
            "Environmental Monitor", "Asset Tracking Tag", "Smart Light Switch", "IoT Hub"
        ]
    },
    "Industrial & Manufacturing": {
        "Machinery & Equipment": [
            "CNC Milling Machine", "Industrial Lathe", "Packaging Machine (Automatic)",
            "Conveyor Belt System", "Assembly Line Equipment", "Press Machine (Hydraulic)",
            "Welding Robot", "Cutting Machine (Plasma)", "Drilling Machine"
        ],
        "Industrial Tools": [
            "Cordless Drill (Heavy Duty)", "Impact Wrench", "Angle Grinder", "Circular Saw",
            "Measuring Tape (25ft)", "Digital Caliper", "Torque Wrench", "Pipe Wrench Set",
            "Socket Set (Metric)", "Screwdriver Set (Professional)"
        ],
        "Raw Materials": [
            "Steel Sheet (4x8ft)", "Aluminum Bar (6061)", "Plastic Pellets (ABS)",
            "Chemical Compound (Bulk)", "Textile Fabric (Yard)", "Wood Plank (Oak)",
            "Copper Wire (Gauge 12)", "Stainless Steel Rod", "Carbon Fiber Sheet"
        ],
        "Industrial Chemicals": [
            "Industrial Lubricant (5-Gallon)", "Solvent (55-Gallon Drum)", "Adhesive (Epoxy)",
            "Protective Coating", "Cleaning Chemical (Bulk)", "Rust Inhibitor",
            "Coolant (Machining)", "Degreaser (Industrial)", "Paint (Industrial Grade)"
        ],
        "Safety Equipment & PPE": [
            "Hard Hat (ANSI Certified)", "Safety Glasses (Anti-Fog)", "Work Gloves (Leather)",
            "Safety Vest (High Visibility)", "Steel Toe Boots", "Ear Protection (Earmuffs)",
            "Respirator (N95)", "Safety Harness", "Face Shield"
        ],
        "Welding Equipment": [
            "MIG Welder (220V)", "Welding Helmet (Auto-Darkening)", "Welding Gloves",
            "Welding Rods (Assorted)", "Cutting Torch", "Welding Table", "Gas Cylinder (Argon)",
            "Welding Wire (Spool)", "Welding Cart"
        ],
        "Mechanical Parts": [
            "Ball Bearing (6205)", "Gear Set (Custom)", "Bolt & Nut Set (Stainless)",
            "O-Ring Kit (Assorted)", "Seal Kit", "Bushing (Bronze)", "Sprocket (40-Tooth)",
            "Chain (Roller)", "Pulley (V-Belt)"
        ],
        "Electrical Components": [
            "Electric Motor (3HP)", "Transformer (Step-Down)", "Circuit Breaker (20A)",
            "Control Panel (Custom)", "Motor Starter", "Variable Frequency Drive",
            "Electrical Wire (12 AWG)", "Terminal Block", "Relay (24V)"
        ],
        "Hydraulic & Pneumatic Systems": [
            "Hydraulic Pump", "Cylinder (Double Acting)", "Hydraulic Valve", "Hydraulic Hose (1/2 inch)",
            "Air Compressor (5HP)", "Pneumatic Cylinder", "Air Valve (Solenoid)", "Pneumatic Fitting Kit"
        ],
        "Packaging Materials": [
            "Cardboard Box (24x18x18)", "Bubble Wrap (12 inch)", "Wooden Pallet (48x40)",
            "Strapping Tape (Heavy Duty)", "Stretch Wrap (18 inch)", "Foam Padding",
            "Corrugated Box (Assorted)", "Packing Peanuts", "Protective Foam"
        ]
    },
    "Facilities & Infrastructure": {
        "Construction Materials": [
            "Concrete Mix (80 lb Bag)", "Rebar (1/2 inch)", "Lumber (2x4x8)", "Insulation (R-19)",
            "Roofing Shingles (Bundle)", "Drywall Sheet (4x8)", "Plywood (3/4 inch)",
            "Cement Block", "Gravel (1 Ton)", "Sand (1 Ton)"
        ],
        "Building Maintenance Supplies": [
            "Interior Paint (Gallon)", "Exterior Paint (Gallon)", "Paint Brush Set",
            "Roller & Tray Set", "Caulk (Silicone)", "Screws (Assorted)", "Nails (Assorted)",
            "Door Hinge Set", "Window Lock", "Door Handle"
        ],
        "Plumbing Equipment": [
            "PVC Pipe (1/2 inch, 10ft)", "Copper Pipe (3/4 inch)", "Pipe Fitting Kit",
            "Faucet (Kitchen)", "Toilet (Complete)", "Water Heater (50-Gallon)",
            "Sump Pump", "Pipe Wrench", "Plumber's Tape"
        ],
        "HVAC Systems": [
            "Air Conditioner Unit (5-Ton)", "Furnace (Gas, 80K BTU)", "Heat Pump System",
            "Ductwork (Sheet Metal)", "Air Filter (20x25x1)", "Thermostat (Programmable)",
            "Ventilation Fan", "HVAC Duct Tape", "Insulation Duct Wrap"
        ],
        "Fire Safety Equipment": [
            "Fire Extinguisher (ABC, 10 lb)", "Smoke Detector", "Carbon Monoxide Detector",
            "Sprinkler Head", "Fire Alarm Panel", "Emergency Exit Sign", "Fire Blanket",
            "Fire Hose (50ft)", "Fire Sprinkler System"
        ],
        "Elevators & Escalators": [
            "Elevator Control System", "Elevator Motor", "Elevator Cable", "Escalator Step",
            "Elevator Maintenance Service", "Elevator Parts Kit", "Escalator Handrail",
            "Elevator Door Operator"
        ],
        "Generators": [
            "Diesel Generator (50kW)", "Natural Gas Generator (30kW)", "Solar Generator (5kW)",
            "Portable Generator (10kW)", "Generator Transfer Switch", "Generator Fuel Tank",
            "Generator Maintenance Kit", "Generator Silencer"
        ],
        "Water Treatment Equipment": [
            "Water Filter System (Whole House)", "Reverse Osmosis System", "Water Softener",
            "Water Testing Kit", "UV Water Purifier", "Carbon Filter Cartridge",
            "Sediment Filter", "Water Treatment Chemicals"
        ],
        "Waste Management Supplies": [
            "Trash Can (55-Gallon)", "Recycling Bin (32-Gallon)", "Waste Bag (55-Gallon)",
            "Composting Bin", "Dumpster (20-Yard)", "Waste Container (Wheeled)",
            "Recycling Container", "Hazardous Waste Container"
        ],
        "Landscaping & Gardening Supplies": [
            "Lawn Mower (Riding)", "Garden Hose (50ft)", "Sprinkler System", "Fertilizer (50 lb)",
            "Garden Tools Set", "Mulch (2 Cubic Yards)", "Seeds (Assorted)", "Plant Pots (Set)",
            "Irrigation Timer", "Garden Soil (Bag)"
        ]
    },
    "Logistics & Transportation": {
        "Vehicles & Fleet Equipment": [
            "Delivery Van (Cargo)", "Forklift (Electric, 5000 lb)", "Pallet Jack (Manual)",
            "Company Car (Sedan)", "Truck (Box Truck)", "Utility Vehicle", "Fleet Vehicle",
            "Electric Vehicle", "Hybrid Vehicle"
        ],
        "Spare Parts": [
            "Engine Oil Filter", "Air Filter (Engine)", "Brake Pad Set", "Tire (Set of 4)",
            "Battery (12V)", "Spark Plug Set", "Radiator", "Alternator", "Starter Motor"
        ],
        "Fuel & Lubricants": [
            "Gasoline (Regular, 100 Gallons)", "Diesel Fuel (100 Gallons)", "Motor Oil (5W-30, Case)",
            "Hydraulic Fluid (5-Gallon)", "Transmission Fluid", "Brake Fluid", "Coolant (Antifreeze)",
            "Grease (Cartridge)"
        ],
        "Shipping & Courier Services": [
            "Express Shipping Service", "Freight Shipping (LTL)", "International Shipping",
            "Packaging Service", "Tracking System License", "Shipping Label Printer",
            "Shipping Scale", "Parcel Service Subscription"
        ],
        "Warehousing Equipment": [
            "Industrial Shelving (5-Tier)", "Pallet Racking System", "Pallet Jack (Electric)",
            "Conveyor Belt (10ft)", "Warehouse Cart", "Storage Rack (Heavy Duty)",
            "Mezzanine System", "Bulk Storage Bin"
        ],
        "Pallets & Containers": [
            "Wooden Pallet (48x40)", "Plastic Pallet (Reusable)", "Shipping Container (20ft)",
            "Storage Bin (55-Gallon)", "Tote Bin (Nestable)", "Gaylord Box",
            "Pallet Wrap (Stretch)", "Pallet Jack (Manual)"
        ],
        "Material Handling Equipment": [
            "Forklift (Diesel, 10K lb)", "Hand Truck (Appliance)", "Crane (Overhead)",
            "Hoist (Chain, 2-Ton)", "Lift Table (Hydraulic)", "Drum Handler",
            "Barrel Lifter", "Stacker (Electric)"
        ],
        "Weighing & Measuring Instruments": [
            "Digital Scale (500 lb)", "Pallet Scale (5000 lb)", "Measuring Tape (100ft)",
            "Digital Caliper", "Level (48 inch)", "Laser Measure", "Angle Finder",
            "Tape Measure (25ft)"
        ],
        "GPS & Tracking Systems": [
            "Fleet Tracking Device", "Asset Tracking Tag (GPS)", "GPS Tracker (Vehicle)",
            "Fleet Management Software", "Telematics System", "GPS Navigation Unit",
            "Tracking Service (Monthly)", "Asset Management Software"
        ],
        "Fleet Maintenance Services": [
            "Vehicle Maintenance Service", "Tire Service", "Oil Change Service",
            "Fleet Inspection Service", "Vehicle Repair Service", "Fleet Washing Service",
            "Preventive Maintenance Program", "Fleet Management Service"
        ]
    },
    "Healthcare & Medical": {
        "Medical Equipment": [
            "Patient Monitor (Vital Signs)", "Defibrillator (AED)", "Ventilator (Portable)",
            "Infusion Pump", "Blood Pressure Monitor", "Pulse Oximeter", "ECG Machine",
            "Ultrasound System", "X-Ray Machine"
        ],
        "Diagnostic Devices": [
            "X-Ray System (Digital)", "Ultrasound Scanner", "Blood Analyzer", "ECG Machine (12-Lead)",
            "Stethoscope (Electronic)", "Thermometer (Digital)", "Blood Glucose Meter",
            "Spirometer", "Otoscope"
        ],
        "Hospital Furniture": [
            "Hospital Bed (Electric)", "Medical Cart (Medication)", "Examination Table",
            "Waiting Room Chair", "Hospital Stretcher", "Wheelchair", "Overbed Table",
            "Medical Cabinet", "Patient Chair"
        ],
        "Pharmaceuticals": [
            "Prescription Medication (Various)", "Vaccine Storage Refrigerator", "First Aid Kit (Comprehensive)",
            "Medication Cart", "Pharmacy Refrigerator", "Controlled Substance Safe",
            "Medication Dispenser", "Pharmaceutical Storage"
        ],
        "Medical Consumables": [
            "Syringes (Disposable, 10ml)", "Bandages (Assorted)", "Medical Gloves (Nitrile, Box)",
            "Face Masks (N95, Box)", "Gauze Pads (Sterile)", "Alcohol Wipes", "Cotton Swabs",
            "Medical Tape", "Surgical Drapes"
        ],
        "Laboratory Equipment": [
            "Microscope (Compound)", "Centrifuge (Benchtop)", "Incubator (Laboratory)",
            "Lab Glassware Set", "Pipette Set", "Laboratory Refrigerator", "Autoclave",
            "Laboratory Balance", "pH Meter"
        ],
        "Surgical Instruments": [
            "Surgical Scalpel Set", "Forceps (Various)", "Surgical Scissors", "Surgical Set (Basic)",
            "Retractor Set", "Surgical Clamps", "Suture Kit", "Surgical Tray",
            "Surgical Instrument Sterilizer"
        ],
        "Health & Safety Supplies": [
            "Hand Sanitizer (Gallon)", "Disinfectant (Hospital Grade)", "Protective Gown (Disposable)",
            "Safety Sign (Biohazard)", "Sharps Container", "Waste Disposal Bag (Medical)",
            "Face Shield", "Protective Eyewear"
        ],
        "Medical IT Systems": [
            "EMR System License", "Medical Software (Practice Management)", "Telemedicine Equipment",
            "Medical Data Management System", "Patient Portal Software", "Medical Billing Software",
            "Radiology Information System", "Laboratory Information System"
        ],
        "Ambulance & Emergency Equipment": [
            "Ambulance (Fully Equipped)", "Stretcher (Ambulance)", "Emergency Medical Kit",
            "Oxygen Tank (Portable)", "Defibrillator (Portable)", "Emergency Response Bag",
            "Spine Board", "Emergency Blanket"
        ]
    },
    "Retail & Consumer": {
        "Apparel & Uniforms": [
            "Work Uniform (Polo Shirt)", "Safety Vest (High Visibility)", "Corporate Apparel (Polo)",
            "Work Shirt (Long Sleeve)", "Work Pants (Durable)", "Apron (Work)", "Coveralls",
            "Work Jacket", "Corporate Logo Shirt"
        ],
        "Footwear": [
            "Safety Boots (Steel Toe)", "Work Shoes (Non-Slip)", "Casual Work Shoes",
            "Athletic Shoes", "Dress Shoes", "Work Boots (Waterproof)", "Safety Sneakers",
            "Slip-Resistant Shoes"
        ],
        "Consumer Electronics": [
            "Smart TV (55 inch)", "Sound Bar (Wireless)", "Gaming Console", "Smart Speaker",
            "Streaming Device", "Smart Home Hub", "Wireless Earbuds", "Portable Speaker",
            "Tablet (10 inch)"
        ],
        "Home Appliances": [
            "Refrigerator (Full Size)", "Washing Machine (Front Load)", "Microwave Oven (Countertop)",
            "Air Purifier (HEPA)", "Coffee Maker (Programmable)", "Toaster Oven", "Blender (Professional)",
            "Vacuum Cleaner (Upright)"
        ],
        "Personal Care Products": [
            "Hand Soap (Antibacterial)", "Shampoo (Bulk)", "Toothpaste (Family Size)",
            "Deodorant (Stick)", "Body Wash", "Hand Lotion", "Toilet Paper (Bulk)",
            "Paper Towels (Bulk)"
        ],
        "Cosmetics & Beauty Products": [
            "Skincare Set", "Makeup Kit (Professional)", "Hair Care Products (Set)",
            "Fragrance (Eau de Toilette)", "Beauty Tools Set", "Nail Care Kit",
            "Facial Cleanser", "Moisturizer"
        ],
        "Food & Beverages": [
            "Snack Variety Pack", "Bottled Water (Case)", "Coffee (Ground, 5 lb)",
            "Tea (Assorted, Box)", "Frozen Meals (Variety)", "Fresh Produce (Seasonal)",
            "Beverages (Assorted)", "Snacks (Bulk)"
        ],
        "Frozen & Packaged Foods": [
            "Frozen Meals (Individual)", "Ice Cream (Gallon)", "Frozen Vegetables (Bag)",
            "Packaged Snacks (Variety)", "Frozen Pizza", "Frozen Entrees", "Frozen Desserts",
            "Packaged Meals"
        ],
        "Household Items": [
            "Kitchenware Set", "Bedding Set (Queen)", "Bath Towels (Set of 4)",
            "Storage Baskets (Set)", "Kitchen Utensils Set", "Dinnerware Set (8-Piece)",
            "Cookware Set", "Home Organization System"
        ],
        "Gift & Promotional Items": [
            "Corporate Gift Basket", "Promotional T-Shirt", "Branded Water Bottle",
            "Award Plaque", "Custom Logo Items", "Promotional Bag", "Gift Card",
            "Corporate Gift Set"
        ]
    },
    "Services & Operations": {
        "Professional Services": [
            "Legal Consultation (Hourly)", "Accounting Services (Monthly)", "Audit Services",
            "Tax Preparation Service", "Business Consulting", "Financial Advisory",
            "Compliance Services", "Risk Management Services"
        ],
        "Consulting Services": [
            "Management Consulting (Project)", "IT Consulting (Hourly)", "Financial Consulting",
            "HR Consulting Services", "Strategy Consulting", "Operations Consulting",
            "Technology Consulting", "Change Management Consulting"
        ],
        "Marketing & Advertising Services": [
            "Digital Marketing Campaign", "Print Advertising (Monthly)", "Event Marketing Services",
            "Branding Services", "Social Media Management", "SEO Services", "Content Marketing",
            "Advertising Agency Services"
        ],
        "Legal Services": [
            "Contract Review Service", "Compliance Audit", "Litigation Services",
            "Corporate Law Services", "Employment Law Consultation", "Intellectual Property Services",
            "Legal Document Preparation", "Regulatory Compliance"
        ],
        "HR & Recruitment Services": [
            "Recruitment Services", "Employee Training Program", "Payroll Processing (Monthly)",
            "Benefits Administration", "HR Consulting", "Background Check Services",
            "Employee Onboarding", "Performance Management System"
        ],
        "Training & Development": [
            "Employee Training Course", "Certification Program", "Workshop (On-Site)",
            "E-Learning Platform License", "Leadership Development", "Technical Training",
            "Safety Training Program", "Professional Development"
        ],
        "Event Management": [
            "Conference Planning Services", "Catering Services (Event)", "Venue Booking Service",
            "Audio-Visual Equipment Rental", "Event Staffing", "Event Decor Services",
            "Photography Services", "Video Production Services"
        ],
        "Travel & Accommodation": [
            "Business Travel Booking", "Hotel Accommodation", "Car Rental Service",
            "Travel Management Services", "Airline Ticket", "Travel Insurance",
            "Corporate Travel Program", "Travel Expense Management"
        ],
        "Facility Management Services": [
            "Cleaning Services (Monthly)", "Maintenance Services", "Security Services (24/7)",
            "Landscaping Services", "Janitorial Services", "HVAC Maintenance",
            "Groundskeeping Services", "Facility Management Contract"
        ],
        "IT Support Services": [
            "Help Desk Support (Monthly)", "Network Support Services", "Software Support",
            "Cloud Services Management", "IT Consulting (Ongoing)", "System Administration",
            "Cybersecurity Services", "IT Infrastructure Management"
        ]
    },
    "Energy & Environment": {
        "Renewable Energy Equipment": [
            "Solar Panel System (10kW)", "Wind Turbine (Small)", "Hydroelectric Generator",
            "Geothermal Heat Pump", "Solar Inverter", "Battery Storage System",
            "Solar Panel Mounting System", "Wind Power Controller"
        ],
        "Solar Panels & Accessories": [
            "Solar Panel (320W)", "Solar Inverter (String)", "Solar Battery (Lithium)",
            "Solar Panel Mount (Roof)", "Solar Charge Controller", "Solar Cable Set",
            "Solar Panel Cleaning Kit", "Solar Monitoring System"
        ],
        "Energy Storage Systems": [
            "Battery Bank (10kWh)", "Grid Storage System", "Backup Battery (Home)",
            "Energy Management System", "Battery Inverter", "Battery Monitoring System",
            "Energy Storage Controller", "Battery Rack System"
        ],
        "Power Generation Equipment": [
            "Generator (Diesel, 50kW)", "Turbine (Gas)", "Power Plant Equipment",
            "Backup Power System", "Cogeneration System", "Microturbine",
            "Fuel Cell System", "Power Generation Controller"
        ],
        "Electrical Distribution Systems": [
            "Switchgear (Medium Voltage)", "Transformer (Distribution)", "Distribution Panel (Main)",
            "Power Cable (Underground)", "Circuit Breaker Panel", "Electrical Meter",
            "Power Distribution Unit", "Electrical Panel Upgrade"
        ],
        "Environmental Monitoring Systems": [
            "Air Quality Monitor", "Water Quality Sensor", "Weather Station (Professional)",
            "Data Logger (Environmental)", "CO2 Monitor", "Particulate Matter Sensor",
            "Environmental Monitoring Software", "Remote Monitoring System"
        ],
        "Pollution Control Equipment": [
            "Air Filter System (HEPA)", "Scrubber System", "Waste Treatment System",
            "Emission Control System", "Dust Collection System", "Fume Extraction System",
            "Water Treatment System", "Pollution Monitoring Equipment"
        ],
        "Recycling Equipment": [
            "Recycling Bin System", "Sorting System (Automated)", "Compactor (Waste)",
            "Recycling Processing Equipment", "Baler (Cardboard)", "Shredder (Document)",
            "Recycling Container (Large)", "Waste Sorting Conveyor"
        ],
        "Water Conservation Systems": [
            "Water Meter (Smart)", "Low-Flow Faucet", "Rainwater Harvesting System",
            "Leak Detection System", "Water Conservation Kit", "Drip Irrigation System",
            "Greywater System", "Water Usage Monitor"
        ],
        "Green Building Materials": [
            "Eco-Friendly Insulation", "Sustainable Lumber", "Energy-Efficient Windows",
            "Solar Tiles", "Green Roof System", "Recycled Building Materials",
            "Low-VOC Paint", "Sustainable Flooring"
        ]
    },
    "Specialized & Emerging": {
        "AI & Automation Systems": [
            "AI Software Platform", "Machine Learning Framework License", "Automation Platform",
            "AI Hardware (GPU Server)", "Natural Language Processing API", "Computer Vision System",
            "AI Development Tools", "Automated Workflow System"
        ],
        "Robotics & Drones": [
            "Industrial Robot (6-Axis)", "Service Robot", "Drone (Commercial)", "Robotic Arm",
            "Autonomous Mobile Robot", "Drone Controller", "Robotic Gripper", "Drone Camera System"
        ],
        "IoT Devices": [
            "Smart Sensor (Temperature)", "Connected Device Hub", "IoT Gateway", "Edge Computing Device",
            "Smart Actuator", "IoT Development Kit", "Sensor Network", "IoT Platform License"
        ],
        "Smart Building Systems": [
            "Building Automation System", "Smart HVAC Controller", "Energy Management System",
            "Occupancy Sensor System", "Smart Lighting Control", "Building Management Software",
            "Smart Access Control", "Integrated Building System"
        ],
        "Cybersecurity Solutions": [
            "Firewall (Enterprise)", "Antivirus Software (Enterprise)", "Encryption Software",
            "Security Services (Managed)", "Intrusion Detection System", "Security Information System",
            "VPN Service (Business)", "Security Audit Service"
        ],
        "Blockchain Services": [
            "Blockchain Platform License", "Cryptocurrency Payment Gateway", "Smart Contract Development",
            "Blockchain Consulting", "Distributed Ledger System", "Blockchain API",
            "Cryptocurrency Wallet Service", "Blockchain Infrastructure"
        ],
        "E-Commerce Platforms": [
            "Online Store Platform", "Payment Gateway Integration", "Shopping Cart Software",
            "Marketplace Service", "E-Commerce Hosting", "Order Management System",
            "Inventory Management Software", "E-Commerce Analytics"
        ],
        "Payment Systems": [
            "POS System (Retail)", "Payment Processor Service", "Mobile Payment Terminal",
            "Card Reader (Contactless)", "Payment Gateway", "Point of Sale Software",
            "Payment Processing Hardware", "Mobile Payment App"
        ],
        "FinTech Solutions": [
            "Financial Software (Enterprise)", "Banking Software", "Accounting Software (Cloud)",
            "Payment App (Business)", "Financial Analytics Platform", "Treasury Management System",
            "Financial Planning Software", "Investment Management Platform"
        ],
        "Business Intelligence & Analytics Tools": [
            "BI Software License", "Data Analytics Platform", "Reporting Tool (Enterprise)",
            "Dashboard Software", "Data Visualization Tool", "Business Analytics Service",
            "Predictive Analytics Software", "Data Warehouse Solution"
        ]
    }
}

def get_products_for_category(parent_category: str, subcategory: str) -> List[str]:
    """Get product names for a specific category."""
    return PRODUCT_NAMES_BY_CATEGORY.get(parent_category, {}).get(subcategory, [])

def get_all_products_for_parent(parent_category: str) -> List[str]:
    """Get all products for a parent category."""
    products = []
    subcategories = PRODUCT_NAMES_BY_CATEGORY.get(parent_category, {})
    for subcat_products in subcategories.values():
        products.extend(subcat_products)
    return products

def get_random_product_for_category(parent_category: str, subcategory: str = None) -> str:
    """Get a random product name for a category."""
    import random
    
    if subcategory:
        products = get_products_for_category(parent_category, subcategory)
    else:
        products = get_all_products_for_parent(parent_category)
    
    if products:
        return random.choice(products)
    return f"Product from {parent_category}"

def get_all_categories_with_products() -> List[tuple]:
    """Get all (parent_category, subcategory) pairs that have products."""
    categories = []
    for parent, subcats in PRODUCT_NAMES_BY_CATEGORY.items():
        for subcat in subcats.keys():
            categories.append((parent, subcat))
    return categories

if __name__ == "__main__":
    # Test the product names
    print(f"Total parent categories: {len(PRODUCT_NAMES_BY_CATEGORY)}")
    total_products = sum(len(products) for subcats in PRODUCT_NAMES_BY_CATEGORY.values() 
                        for products in subcats.values())
    print(f"Total product names: {total_products}")
    print(f"\nSample products from 'Office & Workplace' > 'Office Supplies':")
    for product in get_products_for_category("Office & Workplace", "Office Supplies")[:5]:
        print(f"  - {product}")

