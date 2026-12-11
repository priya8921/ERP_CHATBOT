# Procurement Database Schema - Updated

## Overview

This database schema has been updated with a new hierarchical category structure featuring **520+ realistic categories** organized into 10 parent groups with subcategories and sub-subcategories.

## Category Structure

The new category hierarchy includes:

1. **Office & Workplace** (11 categories)
   - Office Supplies, Stationery, Printers & Scanners, Paper & Printing Materials, Furniture, Storage & Filing Systems, Cleaning & Janitorial Supplies, Breakroom & Pantry Supplies, Lighting & Electrical Fixtures, Security & Surveillance Equipment

2. **IT & Electronics** (12 categories)
   - Laptops & Computers, Servers & Networking Equipment, Mobile Phones & Accessories, Computer Accessories, Software Licenses, Cloud Services, Data Storage Devices, IT Peripherals, UPS & Power Backup, Electronic Components, IoT Devices

3. **Industrial & Manufacturing** (11 categories)
   - Machinery & Equipment, Industrial Tools, Raw Materials, Industrial Chemicals, Safety Equipment & PPE, Welding Equipment, Mechanical Parts, Electrical Components, Hydraulic & Pneumatic Systems, Packaging Materials

4. **Facilities & Infrastructure** (11 categories)
   - Construction Materials, Building Maintenance Supplies, Plumbing Equipment, HVAC Systems, Fire Safety Equipment, Elevators & Escalators, Generators, Water Treatment Equipment, Waste Management Supplies, Landscaping & Gardening Supplies

5. **Logistics & Transportation** (10 categories)
   - Vehicles & Fleet Equipment, Spare Parts, Fuel & Lubricants, Shipping & Courier Services, Warehousing Equipment, Pallets & Containers, Material Handling Equipment, Weighing & Measuring Instruments, GPS & Tracking Systems, Fleet Maintenance Services

6. **Healthcare & Medical** (10 categories)
   - Medical Equipment, Diagnostic Devices, Hospital Furniture, Pharmaceuticals, Medical Consumables, Laboratory Equipment, Surgical Instruments, Health & Safety Supplies, Medical IT Systems, Ambulance & Emergency Equipment

7. **Retail & Consumer** (10 categories)
   - Apparel & Uniforms, Footwear, Consumer Electronics, Home Appliances, Personal Care Products, Cosmetics & Beauty Products, Food & Beverages, Frozen & Packaged Foods, Household Items, Gift & Promotional Items

8. **Services & Operations** (10 categories)
   - Professional Services, Consulting Services, Marketing & Advertising Services, Legal Services, HR & Recruitment Services, Training & Development, Event Management, Travel & Accommodation, Facility Management Services, IT Support Services

9. **Energy & Environment** (10 categories)
   - Renewable Energy Equipment, Solar Panels & Accessories, Energy Storage Systems, Power Generation Equipment, Electrical Distribution Systems, Environmental Monitoring Systems, Pollution Control Equipment, Recycling Equipment, Water Conservation Systems, Green Building Materials

10. **Specialized & Emerging** (10 categories)
    - AI & Automation Systems, Robotics & Drones, IoT Devices, Smart Building Systems, Cybersecurity Solutions, Blockchain Services, E-Commerce Platforms, Payment Systems, FinTech Solutions, Business Intelligence & Analytics Tools

## Database Tables

### Core Master Data (5 tables)
- **suppliers** - Supplier information with realistic company names
- **categories** - Hierarchical category structure (520+ categories)
- **products** - Product catalog with realistic names matching categories
- **departments** - Organizational departments
- **employees** - Employee information

### Procurement Tables (5 tables)
- **purchase_orders** - Purchase orders from suppliers
- **purchase_order_items** - Line items for purchase orders
- **invoices** - Supplier invoices
- **invoice_items** - Line items for invoices
- **contracts** - Supplier contracts

### Sales Tables (5 tables)
- **customers** - Customer information
- **sales_orders** - Sales orders to customers
- **sales_order_items** - Line items for sales orders
- **sales_invoices** - Customer invoices
- **sales_invoice_items** - Line items for sales invoices

## Key Features

1. **Hierarchical Categories**: Self-referential category table supporting parent-child relationships
2. **Realistic Data**: 
   - Realistic supplier company names (e.g., "Acme Manufacturing Co", "Office Depot Business Solutions")
   - Realistic product names matching categories (e.g., "HP LaserJet Pro M404dn", "Herman Miller Aeron Chair")
3. **Product Types**: Support for Raw Materials and Finished Products with relationships
4. **Complete Procurement Flow**: From purchase orders to invoices
5. **Complete Sales Flow**: From sales orders to sales invoices

## Entity Relationship Diagram

See `er_diagram_updated.mmd` for the complete Mermaid ER diagram.

## Data Generation

- **Categories**: ~100 categories in hierarchical structure (software/AI categories removed)
- **Suppliers**: 5,000 suppliers with realistic names
- **Products**: 5,000 products with realistic names
- **All other tables**: 5,000 rows each

## Files

- `schema.sql` - Database schema definition
- `er_diagram_updated.mmd` - Updated Mermaid ER diagram
- `category_structure.py` - Category hierarchy definition
- `product_names.py` - Realistic product names by category
- `supplier_names.py` - Realistic supplier company names
- `generate_csv_files.py` - Script to generate CSV files with new structure
- `regenerate_database.py` - Master script to regenerate entire database
- `reset_vanna_cache.py` - Script to clear Vanna ChromaDB cache
- `clear_semantic_cache.py` - Script to clear Redis Stack semantic cache

## Cache Reset After Database Changes

After updating database data (e.g., category names, product names), you may need to clear caches to ensure the AI models use the latest data:

### When to Reset Caches

- **After data changes**: When category names, product names, or other data values change
- **After schema changes**: When table structures or relationships change
- **After bulk data updates**: When regenerating large amounts of data

### What Gets Cached

1. **Vanna ChromaDB Cache** (`backend/app/chromadb/` or Docker volume `chromadb_data`)
   - Stores database schema (DDL) information
   - Stores example SQL queries
   - Automatically re-introspects schema on next query after clearing

2. **Semantic Cache (Redis Stack)**
   - Stores query/response pairs with vector embeddings
   - Caches LLM responses based on semantic similarity
   - Uses RediSearch index `llm_cache_idx` with prefix `cache:llm:*`

### How to Reset Caches

#### Option 1: Using Scripts (Recommended)

**Reset Vanna Cache:**
```bash
cd backend/database

# Dry run (see what would be deleted)
python reset_vanna_cache.py --dry-run

# Actually reset
python reset_vanna_cache.py

# Or specify custom path
python reset_vanna_cache.py --path /app/chromadb
```

**Clear Semantic Cache:**
```bash
cd backend/database

# Dry run (see what would be deleted)
python clear_semantic_cache.py --dry-run

# Actually clear
python clear_semantic_cache.py

# Clear without recreating index (will auto-create on first use)
python clear_semantic_cache.py --no-recreate-index
```

#### Option 2: Manual Reset

**Vanna Cache:**
```bash
# Stop backend container
docker-compose stop backend

# Delete ChromaDB volume
docker volume rm procurement_chromadb_data

# Or delete directory (if not using Docker volume)
rm -rf backend/app/chromadb

# Restart backend
docker-compose up -d backend
```

**Semantic Cache:**
```bash
# Connect to Redis Stack
docker exec -it procurement-redis-stack redis-cli

# Delete all cache keys
KEYS cache:llm:*
# Then delete each key or use:
DEL cache:llm:*

# Drop and recreate index (optional, will auto-create on first use)
FT.DROPINDEX llm_cache_idx
```

### Verification

After clearing caches, verify the system works correctly:

1. **Test a category-related query:**
   ```
   "Show me products in Office & Workplace category"
   ```

2. **Verify SQL generation:**
   - Check that generated SQL uses new category names
   - Verify results match expected data

3. **Monitor cache rebuild:**
   - New queries will rebuild the cache automatically
   - Check cache hit rates after a few queries

### Important Notes

- **No model retraining needed**: The system uses LLM (GPT-4) dynamically, not a trained model
- **Schema structure unchanged**: Only data values changed, so SQL generation logic remains valid
- **Automatic recovery**: Caches rebuild automatically on next use
- **No downtime**: Can be done without stopping the application (caches rebuild on demand)
- **Low risk**: Schema structure unchanged, so minimal impact

### Troubleshooting

**Vanna cache not clearing:**
- Check file permissions on ChromaDB directory
- Verify path is correct (check Docker volume name)
- Restart backend service after clearing

**Semantic cache not clearing:**
- Verify Redis Stack is running: `docker ps | grep redis-stack`
- Check Redis connection settings in `.env`
- Verify index name matches (default: `llm_cache_idx`)

