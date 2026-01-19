# Azure DevOps Process Template Migration - Python Script

A standalone Python script to migrate process templates between Azure DevOps organizations.

## 📋 What This Script Does

Migrates the following from source to target organization:

✅ **Process Definition** - Creates inherited process in target
✅ **Work Item Types** - Custom WITs with all properties
✅ **Custom Fields** - Organization and WIT-level fields
✅ **States** - Custom workflow states
✅ **Rules** - Workflow automation rules
✅ **Pages** - Custom layout pages
⚠️ **Behaviors** - Partial support (API limitations)
⚠️ **Layout Details** - Groups and controls require manual verification

## 🚀 Quick Start

### Prerequisites

1. **Python 3.7+** installed
2. **Personal Access Tokens (PATs)** for both organizations:
   - **Source**: Work Items (Read)
   - **Target**: Work Items (Read, Write)

### Installation

```bash
# Install required package
pip install requests
```

### Configuration

Edit the script `migrate_process_template.py` and update the configuration section:

```python
# Source Organization
SOURCE_ORG = "contoso"                    # Your source org name
SOURCE_PAT = "abc123xyz..."               # Your source PAT

# Target Organization
TARGET_ORG = "fabrikam"                   # Your target org name
TARGET_PAT = "def456uvw..."               # Your target PAT

# Process Configuration
SOURCE_PROCESS_NAME = "MyCustomAgile"     # Process to migrate
TARGET_PROCESS_NAME = "MyCustomAgile"     # Name in target (can differ)
PARENT_PROCESS = "Agile"                  # Base: Agile, Scrum, CMMI, Basic

# Optional: Filter specific work item types
WORK_ITEM_TYPES = None                    # None = all custom WITs
# WORK_ITEM_TYPES = ["Bug", "Task", "User Story"]  # Or specific types
```

### Run Migration

```bash
python migrate_process_template.py
```

## 📖 How to Get Personal Access Tokens

### Source Organization (Read Access)

1. Go to `https://dev.azure.com/{your-source-org}`
2. Click your profile icon → **Personal access tokens**
3. Click **+ New Token**
4. Configure:
   - **Name**: `Process Migration - Source Read`
   - **Expiration**: Set appropriate expiry
   - **Scopes**:
     - ✅ **Work Items** → **Read**
5. Copy the token immediately (you won't see it again)

### Target Organization (Write Access)

1. Go to `https://dev.azure.com/{your-target-org}`
2. Click your profile icon → **Personal access tokens**
3. Click **+ New Token**
4. Configure:
   - **Name**: `Process Migration - Target Write`
   - **Expiration**: Set appropriate expiry
   - **Scopes**:
     - ✅ **Work Items** → **Read & Write**
5. Copy the token immediately

## 🎯 Example Usage Scenarios

### Scenario 1: Organization Merger

Migrate custom process from Company A to Company B:

```python
SOURCE_ORG = "companyA"
SOURCE_PROCESS_NAME = "CompanyA Agile"

TARGET_ORG = "companyB"
TARGET_PROCESS_NAME = "CompanyA Agile (Imported)"
PARENT_PROCESS = "Agile"
```

### Scenario 2: Dev to Prod Migration

Migrate tested process from dev environment to production:

```python
SOURCE_ORG = "contoso-dev"
SOURCE_PROCESS_NAME = "Experimental Process v2"

TARGET_ORG = "contoso-prod"
TARGET_PROCESS_NAME = "Production Process v2"
PARENT_PROCESS = "Scrum"
```

### Scenario 3: Selective WIT Migration

Only migrate specific work item types:

```python
SOURCE_PROCESS_NAME = "Full Custom Process"
TARGET_PROCESS_NAME = "Bugs Only Process"
WORK_ITEM_TYPES = ["Bug", "Defect"]  # Only these types
```

## 📊 Migration Output

The script provides detailed progress:

```
================================================================================
Azure DevOps Process Template Migration
================================================================================

[1/8] 🔍 Finding source process 'MyCustomAgile'...
  ✓ Found process: MyCustomAgile (ID: abc-123)

[2/8] 📦 Creating target process 'MyCustomAgile'...
  ✓ Created process: MyCustomAgile (ID: def-456)

[3/8] 📋 Loading work item types from source...
  ✓ Found 5 custom work item types

[4/8] 🔧 Migrating organization-level custom fields...
  ✓ Found 12 custom fields
  ✓ Created field: Custom.Priority
  ✓ Created field: Custom.Severity
  ...

[5/8] 🎭 Migrating custom behaviors...
  ✓ Found 2 custom behaviors

[6/8] 📝 Migrating work item types...

  → Migrating 'Bug'...
    ✓ Work item type created
    → Migrating 15 fields...
    → Migrating 2 custom states...
      ✓ Created state: Blocked
      ✓ Created state: On Hold
    → Migrating 3 rules...
      ✓ Created rule: Auto-assign to creator
    → Migrating 1 custom pages...
      ✓ Created page: Risk Assessment

[7/8] 📊 Migration Summary
  Source: MyCustomAgile (contoso)
  Target: MyCustomAgile (fabrikam)
  Migrated 5 work item types

[8/8] ✅ Migration Complete!

================================================================================
Next Steps:
  1. Review the process in target organization
  2. Manually verify layouts and control placements
  3. Test with a sample work item
  4. Consider migrating:
     - Area/Iteration paths (TfsNodeStructureProcessor)
     - Teams (TfsTeamSettingsProcessor)
     - Work items (TfsWorkItemMigrationProcessor)
================================================================================
```

## ⚙️ Advanced Configuration

### Custom Parent Process Selection

Choose the appropriate base process:

```python
# Agile (default)
PARENT_PROCESS = "Agile"

# Scrum
PARENT_PROCESS = "Scrum"

# CMMI
PARENT_PROCESS = "CMMI"

# Basic
PARENT_PROCESS = "Basic"
```

### Programmatic Usage

Use as a library in your own scripts:

```python
from migrate_process_template import ProcessMigrator, AzureDevOpsConfig

# Setup configurations
source = AzureDevOpsConfig("source-org", "source-pat")
target = AzureDevOpsConfig("target-org", "target-pat")

# Create migrator
migrator = ProcessMigrator(source, target)

# List available processes
source_processes = migrator.list_processes(source)
for proc in source_processes:
    print(f"- {proc['name']} (Type: {proc['typeId']})")

# Migrate specific process
result = migrator.migrate_process(
    source_process_name="MyProcess",
    target_process_name="MyProcess_v2",
    parent_process_type="Agile",
    work_item_types=["Bug", "Task"]
)

print(f"Migration result: {result}")
```

## 🔧 Troubleshooting

### Error: "Process not found"

**Problem**: Source process name doesn't exist
**Solution**: Run this to list available processes:

```python
migrator = ProcessMigrator(source, target)
processes = migrator.list_processes(source)
for p in processes:
    print(p['name'])
```

### Error: "401 Unauthorized"

**Problem**: Invalid or expired PAT
**Solution**:
1. Verify PAT hasn't expired
2. Check PAT has correct scopes
3. Ensure PAT is from correct organization

### Error: "409 Conflict - Process already exists"

**Problem**: Target process name already exists
**Solution**: Change `TARGET_PROCESS_NAME` to a different name

### Error: "Field already exists"

**Problem**: Custom field already exists in target
**Solution**: This is normal - script will skip and continue

### Warning: "Behavior migration not fully implemented"

**Problem**: Complex behaviors may not migrate
**Solution**: Manually recreate behaviors in target using Azure DevOps UI

### Layout/Controls Not Perfect

**Problem**: Layout groups and controls may not match exactly
**Solution**: Manually adjust layout in Azure DevOps:
1. Go to Organization Settings → Process
2. Select your migrated process
3. Edit work item type → Layout
4. Arrange groups and controls as needed

## 🆚 Python Script vs C# Migration Tool

| Feature | Python Script | C# Migration Tool |
|---------|--------------|-------------------|
| **Setup** | Simple (pip install) | Complex (build required) |
| **Process Migration** | ✅ Full support | ✅ Full support |
| **Layout Migration** | ⚠️ Partial | ✅ Complete |
| **Behavior Migration** | ⚠️ Limited | ✅ Full |
| **Parallel Processing** | ❌ Sequential | ✅ Parallel |
| **Work Item Migration** | ❌ No | ✅ Yes |
| **Team Settings** | ❌ No | ✅ Yes |
| **Pipeline Migration** | ❌ No | ✅ Yes |
| **Best For** | Quick process copy | Full migration |

**Recommendation**:
- Use **Python script** for quick process template migration only
- Use **C# tool** for complete end-to-end organization migration

## 📚 API Documentation

This script uses the Azure DevOps REST API:

- [Work Item Tracking Process API](https://learn.microsoft.com/en-us/rest/api/azure/devops/processes/processes)
- [Process Work Item Types](https://learn.microsoft.com/en-us/rest/api/azure/devops/processes/work-item-types)
- [Process Fields](https://learn.microsoft.com/en-us/rest/api/azure/devops/processes/fields)
- [Process States](https://learn.microsoft.com/en-us/rest/api/azure/devops/processes/states)
- [Process Rules](https://learn.microsoft.com/en-us/rest/api/azure/devops/processes/rules)
- [Process Layout](https://learn.microsoft.com/en-us/rest/api/azure/devops/processes/layout)

API Version: `7.1-preview`

## 🔒 Security Notes

1. **Never commit PATs to version control**
2. **Use environment variables** for production:

```python
import os

SOURCE_PAT = os.environ.get("AZURE_DEVOPS_SOURCE_PAT")
TARGET_PAT = os.environ.get("AZURE_DEVOPS_TARGET_PAT")
```

3. **Set minimum PAT expiration** and rotate regularly
4. **Use service accounts** for automation scenarios
5. **Audit PAT usage** in organization settings

## 🐛 Known Limitations

1. **Behaviors**: Complex custom behaviors may require manual recreation
2. **Layout Precision**: Group/control placement needs manual verification
3. **Picklists**: Referenced picklists must exist or be created first
4. **Inherited WITs**: Only custom (non-inherited) WITs are migrated
5. **System Fields**: Cannot modify System.* or Microsoft.* fields
6. **State Categories**: Cannot change "Completed" category states
7. **Extensions**: Process extensions not migrated

## 🛠️ Extending the Script

### Add Logging to File

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('migration.log'),
        logging.StreamHandler()
    ]
)
```

### Add Retry Logic

```python
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

def create_session_with_retries():
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('https://', adapter)
    return session
```

### Export/Import Process Definition

```python
# Export to JSON
def export_process_to_json(process_name, output_file):
    migrator = ProcessMigrator(source, target)
    process = migrator.get_process_by_name(source, process_name)

    process_data = {
        "process": process,
        "workItemTypes": migrator.get_process_work_item_types(source, process["typeId"]),
        # ... gather all data
    }

    with open(output_file, 'w') as f:
        json.dump(process_data, f, indent=2)

# Import from JSON
def import_process_from_json(input_file):
    with open(input_file, 'r') as f:
        process_data = json.load(f)

    # Use process_data to create in target
```

## 📞 Support

For issues with:
- **This Python script**: Open an issue in the repository
- **Azure DevOps API**: Check [Microsoft Docs](https://learn.microsoft.com/en-us/rest/api/azure/devops/)
- **C# Migration Tool**: See main repository documentation

## 📄 License

This script is part of the Azure DevOps Migration Tools project.
Check the main repository for license details.

---

**Happy Migrating! 🚀**
