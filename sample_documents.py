#!/usr/bin/env python3
"""
Script to populate the WMS Context API with sample documents.
Run this after starting the API to add sample knowledge base content.
"""

import asyncio
import httpx
import json
from typing import List, Dict, Any


# Sample documents for the WMS Context API
SAMPLE_DOCUMENTS = [
    {
        "id": "inbound_owner_selection",
        "title": "Inbound Order Owner Selection Guide",
        "content": """When processing inbound orders, selecting the correct owner is crucial for proper inventory management. The owner represents the entity that owns the inventory being received.

Steps to select an owner:
1. Click on the Owner dropdown menu in the inbound order interface
2. Review the list of available owners
3. Select the owner that matches your delivery documentation
4. Verify the owner code matches your supplier agreement

Important considerations:
- The owner must be active and have sufficient capacity
- Owner selection affects inventory allocation and billing
- Each owner may have specific receiving requirements
- Wrong owner selection can cause inventory discrepancies

Common owners:
- ACME_001: ACME Corporation (primary warehouse owner)
- SUPPLIER_B: Supplier B (secondary inventory owner)
- TEMP_HOLD: Temporary holding for unassigned inventory""",
        "document_type": "guide",
        "workflow_types": ["inbound_order"],
        "keywords": ["owner", "selection", "inbound", "inventory", "dropdown"],
        "version": "2.1",
        "author": "Warehouse Operations Team"
    },
    {
        "id": "project_selection_procedure",
        "title": "Project Selection for Inbound Orders",
        "content": """After selecting an owner, you must choose the appropriate project for the inbound order. Projects organize inventory by business purpose and facilitate proper tracking.

Project Selection Process:
1. Navigate to the Project field (becomes available after owner selection)
2. Click the Project dropdown
3. Choose from projects associated with the selected owner
4. Verify project status is 'Active'
5. Confirm project capacity is sufficient

Project Types:
- BULK_DELIVERY: For large quantity shipments
- EXPRESS_ORDER: For priority/rush deliveries  
- STANDARD_STOCK: For regular inventory replenishment
- SPECIAL_HANDLING: For items requiring special care

Validation Rules:
- Projects must be linked to the selected owner
- Project must have 'Active' status
- Project capacity must exceed order quantity
- Some projects have restricted item types

Troubleshooting:
- If no projects appear, verify owner selection
- Contact project manager if project is inactive
- Check project permissions if access is denied""",
        "document_type": "procedure",
        "workflow_types": ["inbound_order"],
        "keywords": ["project", "selection", "inbound", "owner", "capacity"],
        "version": "1.5",
        "author": "Project Management Team"
    },
    {
        "id": "warehouse_selection_best_practices",
        "title": "Warehouse Selection Best Practices",
        "content": """Selecting the appropriate warehouse location is the final step in inbound order setup. Proper warehouse selection ensures efficient receiving and optimal inventory placement.

Warehouse Selection Criteria:
1. Proximity to delivery location
2. Available storage capacity
3. Warehouse operating hours
4. Special handling capabilities
5. Integration with transportation systems

Step-by-step process:
1. Access the Warehouse dropdown (available after project selection)
2. Review warehouse options for the selected owner/project combination
3. Check capacity indicators (Green: >75%, Yellow: 50-75%, Red: <50%)
4. Select warehouse based on delivery requirements
5. Confirm selection and proceed to review

Warehouse Types:
- MAIN_WAREHOUSE: Primary receiving facility (24/7 operations)
- OVERFLOW_STORAGE: Secondary storage for excess inventory
- COLD_STORAGE: Temperature-controlled for perishables
- HAZMAT_FACILITY: Specialized for hazardous materials
- CROSS_DOCK: For direct transfer operations

Best Practices:
- Always check capacity before selection
- Consider delivery time windows
- Account for special handling requirements
- Verify warehouse can accommodate vehicle type
- Check for any active restrictions or maintenance""",
        "document_type": "guide",
        "workflow_types": ["inbound_order"],
        "keywords": ["warehouse", "selection", "capacity", "delivery", "storage"],
        "version": "1.8",
        "author": "Warehouse Operations Team"
    },
    {
        "id": "common_inbound_errors",
        "title": "Common Inbound Order Errors and Solutions",
        "content": """This troubleshooting guide covers the most frequent errors encountered during inbound order processing and their solutions.

Error: "Owner not available"
Cause: Selected owner is inactive or has insufficient capacity
Solution: 
- Verify owner status in system
- Contact warehouse manager if owner should be active
- Select alternative owner with available capacity

Error: "Project access denied"
Cause: User lacks permissions or project is restricted
Solution:
- Check user permissions with administrator
- Verify project is assigned to correct owner
- Contact project manager for access

Error: "Warehouse capacity exceeded"
Cause: Selected warehouse cannot accommodate order quantity
Solution:
- Choose alternative warehouse location
- Split order across multiple warehouses
- Schedule delivery for later date when capacity available

Error: "Invalid item type for project"
Cause: Item doesn't match project's allowed categories
Solution:
- Verify item classification in system
- Select appropriate project for item type
- Contact inventory team if item classification is incorrect

Error: "Delivery time window conflict"
Cause: Warehouse not available during scheduled delivery
Solution:
- Check warehouse operating hours
- Reschedule delivery within operating window
- Contact warehouse to arrange special receiving

Prevention Tips:
- Always verify selections before proceeding
- Keep owner/project/warehouse information current
- Regular training on proper selection procedures
- Use system validation checks before finalizing""",
        "document_type": "troubleshooting",
        "workflow_types": ["inbound_order"],
        "keywords": ["errors", "troubleshooting", "solutions", "inbound", "problems"],
        "version": "3.2",
        "author": "Technical Support Team"
    },
    {
        "id": "outbound_item_selection",
        "title": "Outbound Order Item Selection Process",
        "content": """Selecting items for outbound orders requires careful attention to inventory availability, allocation rules, and customer requirements.

Item Selection Process:
1. Access the Item Selection interface
2. Search for items using SKU, description, or barcode
3. Check available quantity and allocated stock
4. Verify item condition and quality grade
5. Select required quantity for order
6. Confirm selection and add to pick list

Inventory Considerations:
- Available Quantity: Total stock minus allocations
- Reserved Stock: Items held for specific orders
- Quality Grades: A (perfect), B (minor defects), C (cosmetic issues)
- Expiration Dates: FIFO (First In, First Out) rules apply
- Location Tracking: Items in multiple warehouse locations

Selection Priority Rules:
1. Oldest inventory first (FIFO)
2. Highest quality grade available
3. Most accessible warehouse location
4. Customer-specific allocation preferences

Common Issues:
- Insufficient quantity: Check alternative locations or partial shipment options
- Quality grade mismatch: Verify customer quality requirements
- Allocation conflicts: Review order priority and reallocation options
- Location accessibility: Consider pick path optimization

Best Practices:
- Always verify item details before selection
- Check customer-specific requirements
- Consider pick path efficiency
- Update inventory counts during selection
- Document any quality or quantity issues""",
        "document_type": "procedure",
        "workflow_types": ["outbound_order"],
        "keywords": ["outbound", "item", "selection", "inventory", "picking"],
        "version": "2.3",
        "author": "Fulfillment Team"
    },
    {
        "id": "inventory_count_procedures",
        "title": "Inventory Count Procedures",
        "content": """Regular inventory counts ensure accurate stock levels and identify discrepancies for resolution.

Count Types:
- Cycle Count: Regular counts of rotating inventory sections
- Full Physical Count: Complete warehouse inventory verification
- Spot Check: Random verification of specific items
- Discrepancy Investigation: Targeted count after system variances

Location Selection Process:
1. Access Inventory Count module
2. Select count type (Cycle/Full/Spot/Investigation)
3. Choose location using dropdown or barcode scan
4. Verify location accessibility and safety
5. Confirm location selection to begin count

Counting Procedures:
1. Scan location barcode to start count
2. Count all items in the location
3. Scan or enter item SKUs and quantities
4. Verify counts against system records
5. Flag discrepancies for investigation
6. Complete count and submit results

Discrepancy Resolution:
- Minor variances (<5%): Automatic system adjustment
- Major variances (>5%): Require supervisor approval
- Significant discrepancies: Trigger investigation workflow
- Recurring issues: Analysis and root cause identification

Quality Checks:
- Verify item condition during count
- Check for damage or quality issues
- Confirm proper storage conditions
- Report safety hazards or concerns

Documentation Requirements:
- Record actual quantities found
- Note any damaged or expired items
- Document storage condition issues
- Capture photos of significant discrepancies""",
        "document_type": "procedure",
        "workflow_types": ["inventory_count"],
        "keywords": ["inventory", "count", "cycle", "location", "discrepancy"],
        "version": "1.9",
        "author": "Inventory Control Team"
    },
    {
        "id": "wms_navigation_basics",
        "title": "WMS System Navigation Basics",
        "content": """Understanding basic navigation in the Warehouse Management System is essential for efficient operations.

Main Navigation Elements:
- Dashboard: Overview of current operations and alerts
- Menu Bar: Access to all system modules
- Search Function: Global search across all system data
- User Profile: Personal settings and preferences
- Help System: Context-sensitive help and documentation

Common Interface Elements:
- Dropdowns: Click to expand options, use search to filter
- Tables: Sort by clicking headers, use filters to narrow results  
- Forms: Required fields marked with asterisk (*)
- Buttons: Primary actions (blue), secondary actions (gray)
- Status Indicators: Green (good), Yellow (warning), Red (error)

Keyboard Shortcuts:
- Ctrl+S: Save current form
- Ctrl+F: Open search dialog
- Escape: Cancel current operation
- Tab: Move to next field
- Enter: Submit form or confirm action

Error Messages:
- Red text: Critical errors requiring attention
- Yellow backgrounds: Warnings that may need action
- Blue info boxes: Helpful information or tips
- Pop-up dialogs: Important notifications or confirmations

Best Practices:
- Save work frequently to prevent data loss
- Use keyboard shortcuts for faster navigation
- Read all warning messages before proceeding
- Keep browser zoom at 100% for optimal display
- Clear cache if experiencing display issues
- Log out properly when finished to maintain security""",
        "document_type": "reference",
        "workflow_types": ["inbound_order", "outbound_order", "inventory_count"],
        "keywords": ["navigation", "interface", "system", "shortcuts", "help"],
        "version": "4.1",
        "author": "System Training Team"
    }
]


async def add_document(client: httpx.AsyncClient, document: Dict[str, Any], base_url: str) -> bool:
    """Add a single document to the API"""
    try:
        print(f"Adding document: {document['title']}")
        
        response = await client.post(
            f"{base_url}/documents",
            json=document,
            timeout=30.0
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"  ✅ Added: {result['document_id']}")
            return True
        else:
            print(f"  ❌ Failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"  ❌ Error adding document: {e}")
        return False


async def check_api_health(client: httpx.AsyncClient, base_url: str) -> bool:
    """Check if the API is healthy and ready"""
    try:
        response = await client.get(f"{base_url}/health", timeout=10.0)
        if response.status_code == 200:
            health_data = response.json()
            if health_data.get("status") == "healthy":
                print("✅ API is healthy and ready")
                return True
        
        print(f"❌ API health check failed: {response.status_code}")
        return False
        
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        return False


async def populate_documents(base_url: str = "http://localhost:8000"):
    """Populate the API with sample documents"""
    print("🚀 Starting document population...")
    print(f"Target API: {base_url}")
    print()
    
    async with httpx.AsyncClient() as client:
        # Check API health first
        if not await check_api_health(client, base_url):
            print("❌ API is not available. Please ensure the API is running.")
            return
        
        print()
        print(f"📚 Adding {len(SAMPLE_DOCUMENTS)} sample documents...")
        print()
        
        success_count = 0
        
        for document in SAMPLE_DOCUMENTS:
            success = await add_document(client, document, base_url)
            if success:
                success_count += 1
            
            # Small delay between requests
            await asyncio.sleep(0.5)
        
        print()
        print(f"📊 Results: {success_count}/{len(SAMPLE_DOCUMENTS)} documents added successfully")
        
        if success_count == len(SAMPLE_DOCUMENTS):
            print("🎉 All documents added successfully!")
        else:
            print("⚠️  Some documents failed to add. Check the logs above for details.")
        
        # Test search functionality
        print()
        print("🔍 Testing search functionality...")
        
        try:
            response = await client.get(f"{base_url}/documents/search?query=owner selection&limit=3")
            if response.status_code == 200:
                results = response.json()
                print(f"✅ Search test successful: Found {len(results['results'])} documents")
            else:
                print(f"❌ Search test failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Search test error: {e}")


def main():
    """Main function to run the document population"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Populate WMS Context API with sample documents")
    parser.add_argument(
        "--url", 
        default="http://localhost:8000",
        help="Base URL of the API (default: http://localhost:8000)"
    )
    
    args = parser.parse_args()
    
    try:
        asyncio.run(populate_documents(args.url))
    except KeyboardInterrupt:
        print("\n🛑 Operation cancelled by user")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


if __name__ == "__main__":
    main()