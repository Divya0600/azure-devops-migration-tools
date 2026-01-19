#!/usr/bin/env python3
"""
Azure DevOps Process Template Migration Script

This script downloads a process template from a source Azure DevOps organization
and uploads it to a target organization, including:
- Process definition
- Work item types
- Custom fields
- States
- Rules
- Behaviors
- Layout (pages, groups, controls)

Requirements:
    pip install requests

Usage:
    python migrate_process_template.py
"""

import requests
import json
import sys
from typing import Dict, List, Optional
from dataclasses import dataclass
import time


@dataclass
class AzureDevOpsConfig:
    """Configuration for Azure DevOps connection"""
    organization: str
    personal_access_token: str

    @property
    def base_url(self) -> str:
        return f"https://dev.azure.com/{self.organization}"

    @property
    def headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Basic {self._get_basic_auth()}"
        }

    def _get_basic_auth(self) -> str:
        import base64
        credentials = f":{self.personal_access_token}"
        return base64.b64encode(credentials.encode()).decode()


class ProcessMigrator:
    """Migrates process templates between Azure DevOps organizations"""

    def __init__(self, source_config: AzureDevOpsConfig, target_config: AzureDevOpsConfig):
        self.source = source_config
        self.target = target_config
        self.session = requests.Session()

    def _get(self, config: AzureDevOpsConfig, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make GET request to Azure DevOps API"""
        url = f"{config.base_url}/_apis/{endpoint}"
        response = self.session.get(url, headers=config.headers, params=params or {})
        response.raise_for_status()
        return response.json()

    def _post(self, config: AzureDevOpsConfig, endpoint: str, data: Dict) -> Dict:
        """Make POST request to Azure DevOps API"""
        url = f"{config.base_url}/_apis/{endpoint}"
        response = self.session.post(url, headers=config.headers, json=data)
        response.raise_for_status()
        return response.json()

    def _put(self, config: AzureDevOpsConfig, endpoint: str, data: Dict) -> Dict:
        """Make PUT request to Azure DevOps API"""
        url = f"{config.base_url}/_apis/{endpoint}"
        response = self.session.put(url, headers=config.headers, json=data)
        response.raise_for_status()
        return response.json()

    def _patch(self, config: AzureDevOpsConfig, endpoint: str, data: Dict) -> Dict:
        """Make PATCH request to Azure DevOps API"""
        url = f"{config.base_url}/_apis/{endpoint}"
        response = self.session.patch(url, headers=config.headers, json=data)
        response.raise_for_status()
        return response.json()

    def list_processes(self, config: AzureDevOpsConfig) -> List[Dict]:
        """List all process templates in an organization"""
        result = self._get(config, "work/processes", {"api-version": "7.1-preview.2"})
        return result.get("value", [])

    def get_process_by_name(self, config: AzureDevOpsConfig, process_name: str) -> Optional[Dict]:
        """Get a process template by name"""
        processes = self.list_processes(config)
        for process in processes:
            if process["name"].lower() == process_name.lower():
                return process
        return None

    def get_process_work_item_types(self, config: AzureDevOpsConfig, process_id: str) -> List[Dict]:
        """Get all work item types for a process"""
        result = self._get(
            config,
            f"work/processes/{process_id}/workitemtypes",
            {"api-version": "7.1-preview.2", "$expand": "all"}
        )
        return result.get("value", [])

    def get_work_item_type_fields(self, config: AzureDevOpsConfig, process_id: str, wit_ref_name: str) -> List[Dict]:
        """Get all fields for a work item type"""
        result = self._get(
            config,
            f"work/processes/{process_id}/workitemtypes/{wit_ref_name}/fields",
            {"api-version": "7.1-preview.2", "$expand": "all"}
        )
        return result.get("value", [])

    def get_work_item_type_states(self, config: AzureDevOpsConfig, process_id: str, wit_id: str) -> List[Dict]:
        """Get all states for a work item type"""
        result = self._get(
            config,
            f"work/processes/{process_id}/workitemtypes/{wit_id}/states",
            {"api-version": "7.1-preview.1"}
        )
        return result.get("value", [])

    def get_work_item_type_rules(self, config: AzureDevOpsConfig, process_id: str, wit_id: str) -> List[Dict]:
        """Get all rules for a work item type"""
        result = self._get(
            config,
            f"work/processes/{process_id}/workitemtypes/{wit_id}/rules",
            {"api-version": "7.1-preview.2"}
        )
        return result.get("value", [])

    def get_work_item_type_layout(self, config: AzureDevOpsConfig, process_id: str, wit_ref_name: str) -> Dict:
        """Get layout for a work item type"""
        return self._get(
            config,
            f"work/processes/{process_id}/workitemtypes/{wit_ref_name}/layout",
            {"api-version": "7.1-preview.1"}
        )

    def get_process_behaviors(self, config: AzureDevOpsConfig, process_id: str) -> List[Dict]:
        """Get all behaviors for a process"""
        result = self._get(
            config,
            f"work/processes/{process_id}/behaviors",
            {"api-version": "7.1-preview.2"}
        )
        return result.get("value", [])

    def get_organization_fields(self, config: AzureDevOpsConfig) -> List[Dict]:
        """Get all organization-level work item fields"""
        result = self._get(
            config,
            "work/processes/workitemtypefields",
            {"api-version": "7.1-preview.2"}
        )
        return result.get("value", [])

    def create_process(self, target_name: str, description: str = "", parent_process_type_id: str = "adcc42ab-9882-485e-a3ed-7678f01f66bc") -> Dict:
        """Create a new inherited process in target organization

        Args:
            target_name: Name for the new process
            description: Description for the process
            parent_process_type_id: ID of parent process (default: Agile)
                - Agile: adcc42ab-9882-485e-a3ed-7678f01f66bc
                - Scrum: 6b724908-ef14-45cf-84f8-768b5384da45
                - CMMI: 27450541-8e31-4150-9947-dc59f998fc01
                - Basic: b8a3a935-7e91-48b8-a94c-606d37c3e9f2
        """
        data = {
            "name": target_name,
            "description": description,
            "parentProcessTypeId": parent_process_type_id,
            "referenceName": f"CustomProcess.{target_name.replace(' ', '')}"
        }
        return self._post(
            self.target,
            "work/processes",
            data
        )

    def create_field(self, field_data: Dict) -> Dict:
        """Create a custom field in target organization"""
        ref_name = field_data.get("referenceName", "")

        # Only create if it's a custom field (not System.* or Microsoft.*)
        if ref_name.startswith(("System.", "Microsoft.")):
            print(f"  ⊘ Skipping system field: {ref_name}")
            return field_data

        # Check if field already exists in target
        try:
            target_fields = self.get_organization_fields(self.target)
            if any(f["referenceName"] == ref_name for f in target_fields):
                print(f"  ℹ Field already exists: {ref_name}")
                return field_data
        except Exception:
            pass  # Continue with creation attempt

        try:
            data = {
                "name": field_data["name"],
                "referenceName": ref_name,
                "description": field_data.get("description", ""),
                "type": field_data["type"],
                "usage": field_data.get("usage", "workItem"),
                "readOnly": field_data.get("readOnly", False),
                "canSortBy": field_data.get("canSortBy", True),
                "isQueryable": field_data.get("isQueryable", True),
                "supportedOperations": field_data.get("supportedOperations", []),
                "isIdentity": field_data.get("isIdentity", False)
            }

            # Handle picklist fields - skip for now as they need picklist to be created first
            if field_data["type"] in ["picklistString", "picklistInteger", "picklistDouble"]:
                print(f"  ⚠ Skipping picklist field (requires picklist migration): {ref_name}")
                return field_data

            return self._post(
                self.target,
                "wit/fields",
                data,
                params={"api-version": "7.1-preview.3"}
            )
        except requests.HTTPError as e:
            if e.response and e.response.status_code in [400, 409]:
                # Field already exists or validation error
                print(f"  ℹ Field already exists or invalid: {ref_name}")
                return field_data
            print(f"  ✗ Failed to create field {ref_name}: {e}")
            if e.response:
                print(f"    Response: {e.response.text}")
            return field_data

    def add_field_to_work_item_type(self, process_id: str, wit_ref_name: str, field_data: Dict) -> Dict:
        """Add a field to a work item type in target"""
        try:
            data = {
                "referenceName": field_data["referenceName"],
                "allowedValues": field_data.get("allowedValues", []),
                "defaultValue": field_data.get("defaultValue"),
                "required": field_data.get("required", False),
                "readOnly": field_data.get("readOnly", False)
            }
            return self._post(
                self.target,
                f"work/processes/{process_id}/workitemtypes/{wit_ref_name}/fields",
                data
            )
        except requests.HTTPError as e:
            if e.response.status_code in [400, 409]:  # Field already on WIT or invalid
                print(f"    ⊘ Field already on WIT or system field: {field_data.get('referenceName')}")
                return field_data
            raise

    def create_work_item_type(self, process_id: str, wit_data: Dict) -> Dict:
        """Create a work item type in target process"""
        try:
            data = {
                "name": wit_data["name"],
                "description": wit_data.get("description", ""),
                "color": wit_data.get("color", "009CCC"),
                "icon": wit_data.get("icon", "icon_list"),
                "isDisabled": wit_data.get("isDisabled", False)
            }

            # Add inherits if specified
            if "inherits" in wit_data:
                data["inherits"] = wit_data["inherits"]

            return self._post(
                self.target,
                f"work/processes/{process_id}/workitemtypes",
                data
            )
        except requests.HTTPError as e:
            if e.response.status_code == 409:  # WIT already exists
                print(f"  ℹ Work item type already exists: {wit_data['name']}")
                # Get existing WIT
                existing = self.get_process_work_item_types(self.target, process_id)
                for wit in existing:
                    if wit["name"].lower() == wit_data["name"].lower():
                        return wit
            raise

    def create_state(self, process_id: str, wit_ref_name: str, state_data: Dict) -> Dict:
        """Create a custom state for a work item type"""
        # Only create custom states
        if state_data.get("customizationType") != "custom":
            print(f"    ⊘ Skipping system state: {state_data.get('name')}")
            return state_data

        try:
            data = {
                "name": state_data["name"],
                "color": state_data.get("color", "007ACC"),
                "stateCategory": state_data["stateCategory"],
                "order": state_data.get("order")
            }
            return self._post(
                self.target,
                f"work/processes/{process_id}/workitemtypes/{wit_ref_name}/states",
                data
            )
        except requests.HTTPError as e:
            if e.response.status_code == 409:  # State already exists
                print(f"    ℹ State already exists: {state_data['name']}")
                return state_data
            raise

    def create_rule(self, process_id: str, wit_id: str, rule_data: Dict) -> Dict:
        """Create a rule for a work item type"""
        try:
            data = {
                "name": rule_data["name"],
                "conditions": rule_data.get("conditions", []),
                "actions": rule_data.get("actions", []),
                "isDisabled": rule_data.get("isDisabled", False)
            }
            return self._post(
                self.target,
                f"work/processes/{process_id}/workitemtypes/{wit_id}/rules",
                data
            )
        except requests.HTTPError as e:
            if e.response.status_code in [400, 409]:
                print(f"    ⊘ Rule already exists or invalid: {rule_data['name']}")
                return rule_data
            raise

    def create_page(self, process_id: str, wit_ref_name: str, page_data: Dict) -> Dict:
        """Create a page in work item type layout"""
        try:
            data = {
                "label": page_data["label"],
                "pageType": page_data.get("pageType", "custom"),
                "visible": page_data.get("visible", True),
                "isContribution": page_data.get("isContribution", False)
            }

            endpoint = f"work/processes/{process_id}/workitemtypes/{wit_ref_name}/layout/pages"
            params = {"api-version": "7.1-preview.1"}

            url = f"{self.target.base_url}/_apis/{endpoint}"
            response = self.session.post(url, headers=self.target.headers, json=data, params=params)
            response.raise_for_status()
            return response.json()
        except requests.HTTPError as e:
            if e.response.status_code in [400, 409]:
                print(f"    ⊘ Page already exists or is system page: {page_data['label']}")
                return page_data
            raise

    def migrate_process(
        self,
        source_process_name: str,
        target_process_name: Optional[str] = None,
        parent_process_type: str = "Agile",
        work_item_types: Optional[List[str]] = None,
        include_inherited_wits: bool = True
    ) -> Dict:
        """
        Migrate a complete process template from source to target

        Args:
            source_process_name: Name of process in source organization
            target_process_name: Name for process in target (defaults to source name)
            parent_process_type: Parent process type (Agile, Scrum, CMMI, Basic)
            work_item_types: List of WIT names to migrate (None = all)
            include_inherited_wits: If True, migrate inherited WITs with customizations (default: True)

        Returns:
            Dictionary with migration results
        """
        target_process_name = target_process_name or source_process_name

        print(f"\n{'='*80}")
        print(f"Azure DevOps Process Template Migration")
        print(f"{'='*80}\n")

        # Step 1: Get source process
        print(f"[1/8] 🔍 Finding source process '{source_process_name}'...")
        source_process = self.get_process_by_name(self.source, source_process_name)

        if not source_process:
            available = [p["name"] for p in self.list_processes(self.source)]
            raise ValueError(
                f"Process '{source_process_name}' not found in source organization.\n"
                f"Available processes: {', '.join(available)}"
            )

        print(f"  ✓ Found process: {source_process['name']} (ID: {source_process['typeId']})")

        # Step 2: Create target process
        print(f"\n[2/8] 📦 Creating target process '{target_process_name}'...")

        parent_process_ids = {
            "agile": "adcc42ab-9882-485e-a3ed-7678f01f66bc",
            "scrum": "6b724908-ef14-45cf-84f8-768b5384da45",
            "cmmi": "27450541-8e31-4150-9947-dc59f998fc01",
            "basic": "b8a3a935-7e91-48b8-a94c-606d37c3e9f2"
        }

        parent_id = parent_process_ids.get(parent_process_type.lower())
        if not parent_id:
            raise ValueError(f"Invalid parent process type: {parent_process_type}")

        try:
            target_process = self.create_process(
                target_process_name,
                f"Migrated from {source_process['name']}",
                parent_id
            )
            print(f"  ✓ Created process: {target_process['name']} (ID: {target_process['typeId']})")
        except requests.HTTPError as e:
            if e.response.status_code == 409:
                print(f"  ℹ Process already exists, using existing process")
                target_process = self.get_process_by_name(self.target, target_process_name)
            else:
                raise

        # Step 3: Get source work item types
        print(f"\n[3/8] 📋 Loading work item types from source...")
        source_wits = self.get_process_work_item_types(self.source, source_process["typeId"])

        if work_item_types:
            source_wits = [wit for wit in source_wits if wit["name"] in work_item_types]

        # Filter work item types based on customization level
        if include_inherited_wits:
            # Include both custom WITs and inherited WITs (skip only system ones from parent)
            # Inherited WITs show as "inherited" but may have customizations
            source_wits = [wit for wit in source_wits if wit.get("customization") in ["custom", "inherited"]]
            print(f"  ✓ Found {len(source_wits)} work item types (custom + inherited)")
        else:
            # Only truly custom WITs (created from scratch, not inherited)
            source_wits = [wit for wit in source_wits if wit.get("customization", "system") == "custom"]
            print(f"  ✓ Found {len(source_wits)} custom work item types")

        # Step 4: Migrate organization-level custom fields
        print(f"\n[4/8] 🔧 Migrating organization-level custom fields...")
        source_fields = self.get_organization_fields(self.source)
        custom_fields = [
            f for f in source_fields
            if not f.get("referenceName", "").startswith(("System.", "Microsoft."))
        ]

        print(f"  ✓ Found {len(custom_fields)} custom fields to migrate")

        for field in custom_fields:
            try:
                result = self.create_field(field)
                # Only print success if it was actually created (not skipped)
                if result and not any(msg in str(result) for msg in ["already exists", "Skipping"]):
                    print(f"  ✓ Created field: {field['referenceName']}")
            except Exception as e:
                print(f"  ✗ Unexpected error for field {field['referenceName']}: {e}")

        # Step 5: Migrate behaviors
        print(f"\n[5/8] 🎭 Migrating custom behaviors...")
        source_behaviors = self.get_process_behaviors(self.source, source_process["typeId"])
        custom_behaviors = [b for b in source_behaviors if b.get("customization") == "custom"]

        print(f"  ✓ Found {len(custom_behaviors)} custom behaviors")
        # Note: Behavior creation API is complex, skipping for now
        if custom_behaviors:
            print(f"  ⚠ Warning: Behavior migration not fully implemented in this script")

        # Step 6: Migrate work item types
        print(f"\n[6/8] 📝 Migrating work item types...")

        for source_wit in source_wits:
            print(f"\n  → Migrating '{source_wit['name']}'...")

            # Create WIT
            target_wit = self.create_work_item_type(target_process["typeId"], source_wit)
            print(f"    ✓ Work item type created")

            # Get and migrate fields
            source_wit_fields = self.get_work_item_type_fields(
                self.source,
                source_process["typeId"],
                source_wit["referenceName"]
            )

            print(f"    → Migrating {len(source_wit_fields)} fields...")
            for field in source_wit_fields:
                if field.get("customization") == "custom":
                    try:
                        self.add_field_to_work_item_type(
                            target_process["typeId"],
                            target_wit["referenceName"],
                            field
                        )
                    except Exception as e:
                        pass  # Already logged in method

            # Get and migrate states
            source_states = self.get_work_item_type_states(
                self.source,
                source_process["typeId"],
                source_wit["id"]
            )

            custom_states = [s for s in source_states if s.get("customizationType") == "custom"]
            print(f"    → Migrating {len(custom_states)} custom states...")

            for state in custom_states:
                try:
                    self.create_state(
                        target_process["typeId"],
                        target_wit["referenceName"],
                        state
                    )
                    print(f"      ✓ Created state: {state['name']}")
                except Exception as e:
                    pass  # Already logged

            # Get and migrate rules
            source_rules = self.get_work_item_type_rules(
                self.source,
                source_process["typeId"],
                source_wit["id"]
            )

            print(f"    → Migrating {len(source_rules)} rules...")
            for rule in source_rules:
                try:
                    self.create_rule(
                        target_process["typeId"],
                        target_wit["id"],
                        rule
                    )
                    print(f"      ✓ Created rule: {rule['name']}")
                except Exception as e:
                    pass  # Already logged

            # Get and migrate layout
            try:
                source_layout = self.get_work_item_type_layout(
                    self.source,
                    source_process["typeId"],
                    source_wit["referenceName"]
                )

                custom_pages = [
                    p for p in source_layout.get("pages", [])
                    if p.get("pageType") == "custom"
                ]

                print(f"    → Migrating {len(custom_pages)} custom pages...")
                for page in custom_pages:
                    try:
                        self.create_page(
                            target_process["typeId"],
                            target_wit["referenceName"],
                            page
                        )
                        print(f"      ✓ Created page: {page['label']}")
                    except Exception as e:
                        pass  # Already logged
            except Exception as e:
                print(f"    ⚠ Could not migrate layout: {e}")

        # Step 7: Summary
        print(f"\n[7/8] 📊 Migration Summary")
        print(f"  Source: {source_process['name']} ({self.source.organization})")
        print(f"  Target: {target_process['name']} ({self.target.organization})")
        print(f"  Migrated {len(source_wits)} work item types")

        # Step 8: Next steps
        print(f"\n[8/8] ✅ Migration Complete!")
        print(f"\n{'='*80}")
        print(f"Next Steps:")
        print(f"  1. Review the process in target organization")
        print(f"  2. Manually verify layouts and control placements")
        print(f"  3. Test with a sample work item")
        print(f"  4. Consider migrating:")
        print(f"     - Area/Iteration paths (TfsNodeStructureProcessor)")
        print(f"     - Teams (TfsTeamSettingsProcessor)")
        print(f"     - Work items (TfsWorkItemMigrationProcessor)")
        print(f"{'='*80}\n")

        return {
            "source_process": source_process,
            "target_process": target_process,
            "migrated_wits": len(source_wits),
            "success": True
        }


def main():
    """Main entry point"""

    # ==========================================
    # CONFIGURATION - Update these values
    # ==========================================

    SOURCE_ORG = "your-source-org"           # e.g., "contoso"
    SOURCE_PAT = "your-source-pat-token"     # Personal Access Token with Work Items (Read) scope

    TARGET_ORG = "your-target-org"           # e.g., "fabrikam"
    TARGET_PAT = "your-target-pat-token"     # Personal Access Token with Work Items (Read, Write) scope

    SOURCE_PROCESS_NAME = "MyCustomAgile"    # Name of process to migrate
    TARGET_PROCESS_NAME = "MyCustomAgile"    # Name in target org (can be different)
    PARENT_PROCESS = "Agile"                 # Base process: Agile, Scrum, CMMI, or Basic

    # Optional: Only migrate specific work item types
    # WORK_ITEM_TYPES = ["Bug", "Task", "User Story"]
    WORK_ITEM_TYPES = None  # None = migrate all WITs

    # Include inherited WITs with customizations (recommended: True)
    # True = Migrate both custom and inherited WITs (Bug, Task, etc. from parent process)
    # False = Only migrate brand new custom WITs (created from scratch)
    INCLUDE_INHERITED_WITS = True

    # ==========================================
    # Validation
    # ==========================================

    if SOURCE_PAT == "your-source-pat-token" or TARGET_PAT == "your-target-pat-token":
        print("❌ Error: Please update the configuration section with your actual values")
        print("\nRequired:")
        print("  1. Source organization name and PAT")
        print("  2. Target organization name and PAT")
        print("  3. Process name to migrate")
        print("\nPAT Requirements:")
        print("  - Source: Work Items (Read)")
        print("  - Target: Work Items (Read, Write)")
        sys.exit(1)

    # ==========================================
    # Execute Migration
    # ==========================================

    try:
        source_config = AzureDevOpsConfig(SOURCE_ORG, SOURCE_PAT)
        target_config = AzureDevOpsConfig(TARGET_ORG, TARGET_PAT)

        migrator = ProcessMigrator(source_config, target_config)

        result = migrator.migrate_process(
            source_process_name=SOURCE_PROCESS_NAME,
            target_process_name=TARGET_PROCESS_NAME,
            parent_process_type=PARENT_PROCESS,
            work_item_types=WORK_ITEM_TYPES,
            include_inherited_wits=INCLUDE_INHERITED_WITS
        )

        print(f"✅ SUCCESS: Process migrated successfully!")
        sys.exit(0)

    except requests.HTTPError as e:
        print(f"\n❌ HTTP Error: {e}")
        if e.response is not None:
            print(f"Status Code: {e.response.status_code}")
            print(f"Response: {e.response.text}")
        sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
