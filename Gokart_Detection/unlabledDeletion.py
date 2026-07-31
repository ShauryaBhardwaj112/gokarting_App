"""
unlabledDeletion.py  —  Remove images that have no annotation label file
=========================================================================
Fixes from original:
  1. f.lower().endwith(...)  →  f.lower().endswith(...)   [typo — missing 's']
  2. os.remove(textfile)     →  os.remove(image_file)     [was deleting the .txt that
                                                            doesn't exist, not the image]
  3. printf(...)             →  print(...)                 [printf doesn't exist in Python]
  4. Added dry_run mode      : set DRY_RUN=True to preview what would be deleted
                               before actually deleting anything
"""

import os

IMAGE_DIR = "images"     # folder containing both images and their .txt labels
DRY_RUN   = True         # ← set False to actually delete files (True = safe preview)

image_exts = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')

image_files = [
    f for f in os.listdir(IMAGE_DIR)
    if os.path.isfile(os.path.join(IMAGE_DIR, f))
    and f.lower().endswith(image_exts)   # FIX 1: endswith not endwith
]

deleted = 0
for image_file in image_files:
    image_name = os.path.splitext(image_file)[0]
    label_file = image_name + ".txt"
    label_path = os.path.join(IMAGE_DIR, label_file)

    if not os.path.exists(label_path):
        image_path = os.path.join(IMAGE_DIR, image_file)

        if DRY_RUN:
            print(f"[DRY RUN] Would delete: {image_file}  (no label {label_file})")
        else:
            os.remove(image_path)         # FIX 2: delete the image, not the label
            print(f"[DELETED] {image_file} — label {label_file} not found")  # FIX 3: print()
        deleted += 1

print(f"\n{'[DRY RUN] ' if DRY_RUN else ''}Total unlabelled images found: {deleted}")
if DRY_RUN and deleted > 0:
    print("Set DRY_RUN = False to actually delete them.")


"""import os
image_directory ="images"

image_files = [f for f in os.listdir(image_directory) if os.path.isfile(os.path.join(image_directory, f)) and f.lower().endwith(('.png','.jpg','.jpeg','.gif','.bmp'))]

for image_file in image_files:
    image_name = os.path.splitext(image_file)[0]
    textfile = image_name +".txt"

    if not os.path.exists(os.path.join(image_directory,textfile)):
        os.remove(os.path.join(image_directory , textfile))
        printf(f"Deleted{image_file} because{textfile} does not exists.")"""