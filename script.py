import hashlib
import json
import shutil
import zipfile
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

# Original Minecraft manifest
SOURCE_JSON = Path("b1.7.3_modded.json")

# ORIGINAL custom JAR.
#
# THIS FILE WILL NEVER BE MODIFIED.
#
CUSTOM_JAR = Path("b1.7.3_modded.jar")

# Temporary cleaned copy.
#
# This is the file that the script is allowed to modify/rebuild.
CLEAN_JAR = Path("b1.7.3_modded_clean.jar")

# Prism instance output
OUTPUT_INSTANCE = Path("Beta_1.7.3_Modded_Prism")

# Prism instance ZIP
OUTPUT_ZIP = Path("Beta_1.7.3_Modded_Prism.zip")


# ============================================================
# PRISM LOCAL LIBRARY
# ============================================================

CUSTOM_LIBRARY_NAME = "custom:customjar:1"
CUSTOM_LIBRARY_FILENAME = "customjar-1.jar"


# ============================================================
# HELPER: SHA-256
# ============================================================

def sha256_file(path):
    """
    Calculate SHA-256 without modifying the file.
    """

    digest = hashlib.sha256()

    with path.open("rb") as f:

        while True:

            data = f.read(1024 * 1024)

            if not data:
                break

            digest.update(data)

    return digest.hexdigest()


# ============================================================
# HELPER: CREATE CLEAN COPY
# ============================================================

def create_clean_jar(source_jar, destination_jar):
    """
    Creates a NEW JAR.

    The source JAR is NEVER modified.

    Removed from the COPY:

        META-INF/MANIFEST.MF
        META-INF/*.SF
        META-INF/*.RSA
        META-INF/*.DSA
        META-INF/*.EC

    These files can contain old SHA1/signature information that
    no longer matches a modified Minecraft.class.
    """

    print()
    print("=" * 60)
    print("CREATING CLEAN COPY OF CUSTOM JAR")
    print("=" * 60)

    print()
    print("Original:")
    print(f"  {source_jar.resolve()}")

    print()
    print("Clean copy:")
    print(f"  {destination_jar.resolve()}")

    # Make sure we're never accidentally replacing the original.
    source_resolved = source_jar.resolve()
    destination_resolved = destination_jar.resolve()

    if source_resolved == destination_resolved:
        raise RuntimeError(
            "SAFETY ERROR:\n"
            "The clean JAR destination is the same as the original JAR.\n"
            "The original JAR will NOT be modified."
        )

    # Delete an old clean copy if it exists.
    if destination_jar.exists():
        print()
        print("Deleting previous clean copy...")
        destination_jar.unlink()

    removed_files = []

    with zipfile.ZipFile(
        source_jar,
        "r"
    ) as source:

        with zipfile.ZipFile(
            destination_jar,
            "w",
            compression=zipfile.ZIP_DEFLATED
        ) as destination:

            for item in source.infolist():

                name = item.filename.replace(
                    "\\",
                    "/"
                )

                upper_name = name.upper()

                # ------------------------------------------------
                # Remove manifest
                # ------------------------------------------------

                if upper_name == "META-INF/MANIFEST.MF":

                    removed_files.append(name)

                    print(
                        f"  Removing manifest: {name}"
                    )

                    continue

                # ------------------------------------------------
                # Remove Java signature files
                # ------------------------------------------------

                if upper_name.startswith("META-INF/"):

                    filename = upper_name.split("/")[-1]

                    if (
                        filename.endswith(".SF")
                        or filename.endswith(".RSA")
                        or filename.endswith(".DSA")
                        or filename.endswith(".EC")
                    ):

                        removed_files.append(name)

                        print(
                            f"  Removing signature: {name}"
                        )

                        continue

                # ------------------------------------------------
                # Copy everything else
                # ------------------------------------------------

                data = source.read(item)

                destination.writestr(
                    item,
                    data
                )

    print()
    print(
        f"Removed {len(removed_files)} signature/manifest file(s)."
    )

    return removed_files


# ============================================================
# CHECK INPUT FILES
# ============================================================

print("=" * 60)
print("CHECKING INPUT FILES")
print("=" * 60)

if not SOURCE_JSON.exists():

    raise FileNotFoundError(
        "\nCould not find:\n"
        f"  {SOURCE_JSON.resolve()}\n\n"
        "Put the JSON file next to this Python script."
    )


if not CUSTOM_JAR.exists():

    raise FileNotFoundError(
        "\nCould not find your ORIGINAL custom JAR:\n"
        f"  {CUSTOM_JAR.resolve()}\n\n"
        "Put b1.7.3_modded.jar next to this Python script."
    )


if CUSTOM_JAR.suffix.lower() != ".jar":

    raise RuntimeError(
        "The custom client must be a .jar file."
    )


# ============================================================
# PROTECT ORIGINAL JAR
# ============================================================

print()
print("=" * 60)
print("PROTECTING ORIGINAL JAR")
print("=" * 60)

original_hash_before = sha256_file(
    CUSTOM_JAR
)

original_size_before = CUSTOM_JAR.stat().st_size

print()
print("Original JAR:")
print(f"  {CUSTOM_JAR.resolve()}")

print()
print("Original size:")
print(f"  {original_size_before:,} bytes")

print()
print("Original SHA-256:")
print(f"  {original_hash_before}")


# ============================================================
# READ SOURCE MANIFEST
# ============================================================

print()
print("=" * 60)
print("READING MINECRAFT MANIFEST")
print("=" * 60)

with SOURCE_JSON.open(
    "r",
    encoding="utf-8"
) as f:

    vanilla = json.load(f)


required_fields = [
    "id",
    "mainClass",
    "libraries"
]

for field in required_fields:

    if field not in vanilla:

        raise RuntimeError(
            f"The source JSON is missing:\n  {field}"
        )


minecraft_version = vanilla["id"]


print()
print("Minecraft ID:")
print(f"  {minecraft_version}")

print()
print("Main class:")
print(f"  {vanilla['mainClass']}")


# ============================================================
# CREATE CLEAN COPY
# ============================================================

create_clean_jar(
    CUSTOM_JAR,
    CLEAN_JAR
)


# ============================================================
# VERIFY ORIGINAL JAR WAS NOT MODIFIED
# ============================================================

print()
print("=" * 60)
print("VERIFYING ORIGINAL JAR")
print("=" * 60)

original_hash_after = sha256_file(
    CUSTOM_JAR
)

original_size_after = CUSTOM_JAR.stat().st_size


if original_hash_before != original_hash_after:

    raise RuntimeError(
        "\nSAFETY FAILURE!\n\n"
        "The original JAR changed while the script was running.\n\n"
        f"Before:\n{original_hash_before}\n\n"
        f"After:\n{original_hash_after}"
    )


if original_size_before != original_size_after:

    raise RuntimeError(
        "\nSAFETY FAILURE!\n\n"
        "The original JAR's size changed."
    )


print()
print("Original JAR is unchanged.")

print()
print("SHA-256 still:")
print(f"  {original_hash_after}")


# ============================================================
# VERIFY CLEAN COPY
# ============================================================

print()
print("=" * 60)
print("VERIFYING CLEAN COPY")
print("=" * 60)

if not CLEAN_JAR.exists():

    raise RuntimeError(
        "The clean JAR was not created."
    )


clean_size = CLEAN_JAR.stat().st_size

if clean_size == 0:

    raise RuntimeError(
        "The clean JAR is empty."
    )


print()
print("Clean JAR:")
print(f"  {CLEAN_JAR.resolve()}")

print()
print("Clean JAR size:")
print(f"  {clean_size:,} bytes")


# ============================================================
# VERIFY MINECRAFT.CLASS
# ============================================================

required_class = (
    "net/minecraft/client/Minecraft.class"
)

print()
print("Checking for:")
print(f"  {required_class}")


with zipfile.ZipFile(
    CLEAN_JAR,
    "r"
) as jar:

    clean_entries = {
        name.replace("\\", "/")
        for name in jar.namelist()
    }


if required_class not in clean_entries:

    raise RuntimeError(
        "\nMinecraft.class was not found in the CLEAN JAR.\n\n"
        "Expected:\n"
        f"  {required_class}"
    )


print()
print("Minecraft.class FOUND.")


# ============================================================
# VERIFY NO SIGNATURE FILES REMAIN
# ============================================================

remaining_signatures = []

for name in clean_entries:

    upper_name = name.upper()

    if not upper_name.startswith("META-INF/"):
        continue

    filename = upper_name.split("/")[-1]

    if (
        filename.endswith(".SF")
        or filename.endswith(".RSA")
        or filename.endswith(".DSA")
        or filename.endswith(".EC")
    ):

        remaining_signatures.append(name)


if remaining_signatures:

    raise RuntimeError(
        "\nSignature files remain in the clean JAR:\n\n"
        + "\n".join(
            f"  {x}"
            for x in remaining_signatures
        )
    )


print()
print("No Java signature files remain.")


# ============================================================
# CLEAN OLD OUTPUT
# ============================================================

print()
print("=" * 60)
print("CLEANING OLD PRISM OUTPUT")
print("=" * 60)

if OUTPUT_INSTANCE.exists():

    print(
        f"Removing:\n  {OUTPUT_INSTANCE.resolve()}"
    )

    shutil.rmtree(
        OUTPUT_INSTANCE
    )


if OUTPUT_ZIP.exists():

    print(
        f"Removing:\n  {OUTPUT_ZIP.resolve()}"
    )

    OUTPUT_ZIP.unlink()


# ============================================================
# CREATE INSTANCE DIRECTORIES
# ============================================================

patches_dir = (
    OUTPUT_INSTANCE /
    "patches"
)

libraries_dir = (
    OUTPUT_INSTANCE /
    "libraries"
)

patches_dir.mkdir(
    parents=True,
    exist_ok=True
)

libraries_dir.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# COPY CLEAN JAR INTO PRISM INSTANCE
# ============================================================

instance_jar = (
    libraries_dir /
    CUSTOM_LIBRARY_FILENAME
)

print()
print("=" * 60)
print("INSTALLING CLEAN JAR INTO PRISM INSTANCE")
print("=" * 60)

shutil.copy2(
    CLEAN_JAR,
    instance_jar
)

print()
print("Installed:")
print(
    f"  {instance_jar.resolve()}"
)


# ============================================================
# VERIFY INSTANCE JAR
# ============================================================

if not instance_jar.exists():

    raise RuntimeError(
        "The custom JAR was not copied into the instance."
    )


instance_hash = sha256_file(
    instance_jar
)

clean_hash = sha256_file(
    CLEAN_JAR
)


if instance_hash != clean_hash:

    raise RuntimeError(
        "\nThe JAR changed while being copied."
    )


print()
print("Instance JAR verified.")


# ============================================================
# CREATE MMC-PACK.JSON
# ============================================================

mmc_pack = {
    "formatVersion": 1,

    "components": [
        {
            "uid": "net.minecraft",
            "version": minecraft_version,
            "important": True
        },
        {
            "uid": "customjar",
            "version": "1"
        }
    ]
}


mmc_pack_file = (
    OUTPUT_INSTANCE /
    "mmc-pack.json"
)


with mmc_pack_file.open(
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        mmc_pack,
        f,
        indent=2
    )

    f.write("\n")


# ============================================================
# CREATE INSTANCE.CFG
# ============================================================

instance_cfg = """\
[General]
InstanceType=OneSix
name=Beta 1.7.3 Modded
OverrideJavaLocation=false
OverrideJavaArgs=false
"""


(
    OUTPUT_INSTANCE /
    "instance.cfg"
).write_text(
    instance_cfg,
    encoding="utf-8"
)


# ============================================================
# CREATE ORIGINAL MINECRAFT COMPONENT
# ============================================================

minecraft_patch = {
    "formatVersion": 1,

    "uid": "net.minecraft",

    "version": minecraft_version,

    "name": "Minecraft Beta 1.7.3",

    "type": vanilla.get(
        "type",
        "old_beta"
    ),

    "releaseTime": vanilla.get(
        "releaseTime"
    ),

    "mainClass": vanilla["mainClass"],

    "minecraftArguments": vanilla.get(
        "minecraftArguments",
        ""
    ),

    "libraries": vanilla.get(
        "libraries",
        []
    ),

    "assetIndex": vanilla.get(
        "assetIndex"
    ),

    "assets": vanilla.get(
        "assets"
    ),

    "javaVersion": vanilla.get(
        "javaVersion",
        {
            "component": "jre-legacy",
            "majorVersion": 8
        }
    ),

    "compatibleJavaMajors": [8]
}


# Remove null values
minecraft_patch = {
    key: value
    for key, value in minecraft_patch.items()
    if value is not None
}


minecraft_patch_file = (
    patches_dir /
    "net.minecraft.json"
)


with minecraft_patch_file.open(
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        minecraft_patch,
        f,
        indent=2
    )

    f.write("\n")


# ============================================================
# CREATE CUSTOM JAR COMPONENT
# ============================================================

custom_patch = {
    "formatVersion": 1,

    "uid": "customjar",

    "version": "1",

    "name": "b1.7.3_modded custom client",

    "mainJar": {
        "name": CUSTOM_LIBRARY_NAME,
        "MMC-hint": "local",
        "MMC-displayname": CUSTOM_LIBRARY_FILENAME
    }
}


custom_patch_file = (
    patches_dir /
    "customjar.json"
)


with custom_patch_file.open(
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        custom_patch,
        f,
        indent=2
    )

    f.write("\n")


# ============================================================
# CREATE README
# ============================================================

readme = f"""\
Beta 1.7.3 Modded Prism Instance
=================================

Original JAR
------------

The original custom JAR supplied to this script was:

    {CUSTOM_JAR.name}

The script NEVER modifies this file.

A separate cleaned copy was created:

    {CLEAN_JAR.name}

The cleaned copy has its old Java signature/manifest information
removed so that modified Minecraft classes do not trigger stale
SHA1 verification errors.

The cleaned copy is then installed into the Prism instance as:

    libraries/{CUSTOM_LIBRARY_FILENAME}

Minecraft class verified:

    net/minecraft/client/Minecraft.class

Original JAR SHA-256:

    {original_hash_before}

Clean JAR SHA-256:

    {clean_hash}

Prism library coordinate:

    {CUSTOM_LIBRARY_NAME}
"""


(
    OUTPUT_INSTANCE /
    "README.txt"
).write_text(
    readme,
    encoding="utf-8"
)


# ============================================================
# SHOW INSTANCE STRUCTURE
# ============================================================

print()
print("=" * 60)
print("INSTANCE STRUCTURE")
print("=" * 60)

for file in sorted(
    OUTPUT_INSTANCE.rglob("*")
):

    if file.is_file():

        print(
            "  " +
            str(
                file.relative_to(
                    OUTPUT_INSTANCE
                )
            )
        )


# ============================================================
# CREATE ZIP
# ============================================================

print()
print("=" * 60)
print("CREATING PRISM ZIP")
print("=" * 60)

with zipfile.ZipFile(
    OUTPUT_ZIP,
    "w",
    compression=zipfile.ZIP_DEFLATED
) as z:

    for file in OUTPUT_INSTANCE.rglob("*"):

        if file.is_file():

            z.write(
                file,
                file.relative_to(
                    OUTPUT_INSTANCE
                )
            )


# ============================================================
# VERIFY ZIP
# ============================================================

expected_zip_entry = (
    "libraries/" +
    CUSTOM_LIBRARY_FILENAME
)


with zipfile.ZipFile(
    OUTPUT_ZIP,
    "r"
) as z:

    zip_names = {
        name.replace("\\", "/")
        for name in z.namelist()
    }


if expected_zip_entry not in zip_names:

    raise RuntimeError(
        "\nThe custom JAR was not included in the ZIP.\n\n"
        f"Expected:\n  {expected_zip_entry}"
    )


# ============================================================
# FINAL ORIGINAL JAR CHECK
# ============================================================

final_original_hash = sha256_file(
    CUSTOM_JAR
)


if final_original_hash != original_hash_before:

    raise RuntimeError(
        "\nFINAL SAFETY CHECK FAILED!\n\n"
        "The original JAR has changed.\n"
        "Before:\n"
        f"  {original_hash_before}\n"
        "After:\n"
        f"  {final_original_hash}"
    )


# ============================================================
# FINISHED
# ============================================================

print()
print("=" * 60)
print("SUCCESS")
print("=" * 60)

print()
print("ORIGINAL JAR — UNTOUCHED:")
print(
    f"  {CUSTOM_JAR.resolve()}"
)

print()
print("CLEAN COPY:")
print(
    f"  {CLEAN_JAR.resolve()}"
)

print()
print("PRISM INSTANCE:")
print(
    f"  {OUTPUT_INSTANCE.resolve()}"
)

print()
print("PRISM JAR:")
print(
    f"  {instance_jar.resolve()}"
)

print()
print("ZIP:")
print(
    f"  {OUTPUT_ZIP.resolve()}"
)

print()
print("Original SHA-256:")
print(
    f"  {original_hash_before}"
)

print()
print("Final Original SHA-256:")
print(
    f"  {final_original_hash}"
)

print()
print("The original JAR was NOT modified.")

print()
print("Done.")
