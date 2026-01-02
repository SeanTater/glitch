# Hard Link Workflow for Safe Photo Organization

## Overview

Using hard links (`cp -rl`) creates a **clever workaround** for organizing photos while keeping Digikam working with the original structure.

## How It Works

### Hard Links Explained

A hard link is **another directory entry pointing to the same file**:

```
Original:     /Photos/IMG_1234.jpg  ─┐
                                     ├─→ [Inode 12345] (actual file data)
Hard link:    /Photos-glitch/IMG_1234.jpg ─┘
```

**Key properties:**
- ✅ **Same file data** - Both paths point to identical physical data
- ✅ **No extra disk space** - Only duplicate directory metadata
- ✅ **Independent paths** - Moving one doesn't affect the other
- ✅ **Shared content** - Changes to file *content* affect both (but glitch only reads)

## Setup Instructions

### 1. Create Hard-Linked Copy

```bash
# Navigate to parent directory
cd /media/sean-gallagher/Experiment03

# Create hard-linked copy (instant, no disk space!)
cp -rl Photos Photos-glitch

# Verify it worked
du -sh Photos         # Shows actual size
du -sh Photos-glitch  # Shows same size (but uses almost no extra space)
df -h .               # Disk usage barely increased
```

**Result:**
- `Photos/` - Original for Digikam
- `Photos-glitch/` - Copy for glitch (hard links to same files)

### 2. Copy Digikam Database

```bash
# Copy Digikam DB to glitch directory (for read-only access)
cp Photos/digikam4.db Photos-glitch/digikam4.db
```

Or keep it separate and point to original.

### 3. Configure Glitch

```bash
# Point glitch to the hard-linked copy
export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos-glitch"

# Add to ~/.bashrc to make permanent
echo 'export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos-glitch"' >> ~/.bashrc
```

### 4. Use Glitch with Organization

Now you can **safely organize photos** in the glitch copy:

```bash
# Enable file organization (moves files in Photos-glitch/)
glitch add new_photos/ --organize --context "Weekend trip"

# Files will be organized into:
# /media/.../Photos-glitch/organized/2024/2024-12-29/IMG_1234.jpg
```

**What happens:**
- ✅ File **moves** in `Photos-glitch/` → Goes to `organized/YYYY/YYYY-MM-DD/`
- ✅ Original in `Photos/` → **Stays in original location**
- ✅ Digikam → **Still works** with original paths
- ✅ Hard link → **Still valid**, just at new path in glitch copy

## Directory Structure

```
/media/sean-gallagher/Experiment03/
├── Photos/                    # Original (for Digikam)
│   ├── digikam4.db
│   ├── Google Photos/
│   │   └── IMG_1234.jpg       # Original path (Digikam knows about this)
│   └── Moments/
│
└── Photos-glitch/             # Hard-linked copy (for glitch)
    ├── digikam4.db            # Copy for read-only access
    ├── glitch.db              # Glitch's database
    ├── organized/             # Organized photos moved here
    │   └── 2024/
    │       └── 2024-12-29/
    │           └── IMG_1234.jpg  # Same file, different path!
    └── Google Photos/         # May become empty as files are organized
```

## Usage Patterns

### Add Photos With Organization

```bash
# Caption, index, AND organize by date
glitch add ~/Downloads/NewPhotos --context "Birthday party"
```

### Search Photos

```bash
# Works regardless of organization
glitch search "sunset mountain"
glitch search "photos with Sean"
```

## What's Safe vs Unsafe

| Operation | Original (`Photos/`) | Glitch Copy (`Photos-glitch/`) |
|-----------|---------------------|--------------------------------|
| **Move/rename file** | ❌ Breaks Digikam | ✅ Safe! |
| **Delete file** | ❌ Deletes for both | ⚠️ Reduces link count |
| **Modify file content** | ❌ Affects both | ❌ Affects both |
| **Read file** | ✅ Safe | ✅ Safe |
| **Create `glitch.db`** | ⚠️ Clutters Digikam | ✅ Perfect! |

**Glitch only reads files**, so the "modify content" risk doesn't apply!

## Benefits

✅ **Zero disk overhead** - Hard links are free
✅ **Digikam protected** - Original paths never change
✅ **Organization enabled** - Can move files in glitch copy
✅ **Reversible** - Original always pristine
✅ **Fast** - `cp -rl` is instant (just creates directory entries)

## Advanced: Disk Space

```bash
# Check actual disk usage
du -sh --apparent-size Photos-glitch  # Shows "size" (counts hard links)
du -sh Photos-glitch                   # Shows actual disk usage (minimal)

# See hard link counts
ls -li Photos/Google\ Photos/IMG_1234.jpg
ls -li Photos-glitch/organized/2024/2024-12-29/IMG_1234.jpg
# Same inode number = same file!
```

## Cleanup

If you want to remove the hard-linked copy:

```bash
# Safe to delete - original remains
rm -rf Photos-glitch
```

This deletes the hard links but **not the original files** in `Photos/`.

## Recommendation

This is an **excellent** solution that gives you:
1. Full organization capabilities
2. Digikam compatibility
3. No extra disk space
4. Complete safety

**Verdict:** Go ahead and use `--organize` freely! 🎉
