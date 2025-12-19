#!/usr/bin/env python
# -*- coding: utf-8 -*-
import plistlib
import pprint
import sys
import os

# Database cache
PCI_DB = {}
USB_DB = {}
DB_LOADED = False

def clear_screen():
    if os.name == 'nt':
        _ = os.system('cls')
    else:
        _ = os.system('clear')

def print_usage():
    print("""
.──────..──────..──────..──────..──────..──────.
│K.──. ││E.──. ││╳.──. ││T.──. ││E.──. ││R.──. │
│ :╱╲: ││ (╲╱) ││ :╱╲: ││ :╱╲: ││ (╲╱) ││ :(): │
│ :╲╱: ││ :╲╱: ││ (__) ││ (__) ││ :╲╱: ││ ()() │
│ '──'K││ '──'E││ '──'╳││ '──'T││ '──'E││ '──'R│
`──────'`──────'`──────'`──────'`──────'`──────'
    """)
    print("""
    XNU Kernel Extension Enchanted Reader
    """)
    print("Usage: kexter.py [options] </path/to/extension.kext>")
    print("\nOptions:")
    print("  -h, --help       Show this help message")
    print("  -v, --verbose    Enable verbose output")
    print("  -d, --dump       Dump raw Info.plist content")
    print("")

def load_id_database(file_name):
    """
    Parses pci.ids or usb.ids into a dict structure:
    { 'vendor_id': { 'name': 'Vendor Name', 'devices': { 'dev_id': 'Dev Name' } } }
    """
    db = {}
    
    # Resolve path relative to the script
    script_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    # Check strict relative path first (src/../data)
    db_path = os.path.join(script_dir, "..", "data", file_name)
    
    if not os.path.exists(db_path):
        # Fallback: check if data folder is in current directory
        db_path = os.path.join(script_dir, "data", file_name)
        if not os.path.exists(db_path):
            return db

    try:
        f = open(db_path, "r")
        current_vendor = None
        
        for line in f:
            # Skip comments and empty lines
            if line.startswith("#") or not line.strip():
                continue
                
            # Vendor line (no tab, 4 hex chars)
            if not line.startswith("\t"):
                # Syntax: vvvv  Vendor Name
                parts = line.strip().split("  ", 1)
                if len(parts) == 2:
                    vid = parts[0].strip()
                    name = parts[1].strip()
                    # Validate hex
                    if len(vid) == 4:
                        current_vendor = vid
                        db[current_vendor] = {'name': name, 'devices': {}}
                        
            # Device line (one tab, 4 hex chars)
            elif line.startswith("\t") and not line.startswith("\t\t"):
                # Syntax: \tdddd  Device Name
                if current_vendor:
                    parts = line.strip().split("  ", 1)
                    if len(parts) == 2:
                        did = parts[0].strip()
                        dname = parts[1].strip()
                        if len(did) == 4:
                            db[current_vendor]['devices'][did] = dname
                            
        f.close()
    except:
        pass
        
    return db

def ensure_dbs_loaded():
    global PCI_DB, USB_DB, DB_LOADED
    if not DB_LOADED:
        print("[-] Loading ID databases...")
        PCI_DB = load_id_database("pci.ids")
        USB_DB = load_id_database("usb.ids")
        DB_LOADED = True

def lookup_usb_name(vendor_id, device_id):
    """
    vendor_id, device_id: strings (e.g. '05ac', '1234')
    Returns: Pretty string or None
    """
    ensure_dbs_loaded()
    vendor = USB_DB.get(vendor_id.lower())
    if vendor:
        v_name = vendor['name']
        d_name = vendor['devices'].get(device_id.lower(), "Unknown Device")
        return "%s %s" % (v_name, d_name)
    return None

def lookup_pci_name(vendor_id, device_id):
    """
    vendor_id, device_id: strings (e.g. '1af4', '1050')
    Returns: Pretty string or None
    """
    ensure_dbs_loaded()
    vendor = PCI_DB.get(vendor_id.lower())
    if vendor:
        v_name = vendor['name']
        d_name = vendor['devices'].get(device_id.lower(), "Unknown Device")
        return "%s %s" % (v_name, d_name)
    return None

def demangle_match_string(match_str):
    s = match_str.strip().lower()
    
    # 0xDDDDVVVV (Device High, Vendor Low)
    if s.startswith("0x") and len(s) == 10:
        device_hex = s[2:6]
        vendor_hex = s[6:10]
        
        name = lookup_pci_name(vendor_hex, device_hex) or lookup_usb_name(vendor_hex, device_hex)
        if name:
            return "%s (%s)" % (match_str, name)

    # pciVVVV,DDDD (Vendor, Device)
    if s.startswith("pci") and "," in s:
        try:
            parts = s[3:].split(",")
            if len(parts) == 2:
                vendor_hex = parts[0].strip()
                device_hex = parts[1].strip()
                
                name = lookup_pci_name(vendor_hex, device_hex)
                if name:
                    return "%s (%s)" % (match_str, name)
        except:
            pass
            
    return match_str

def generate_tree(startpath):
    # We walk slightly differently to control the output format manually
    # for a pretty tree, no matter the OS version
    tree_str = ""
    
    # Calculate offset based on startpath length to print relative paths
    start_len = len(startpath.rstrip(os.sep))
    
    for root, dirs, files in os.walk(startpath):
        # Sort in-place for Python 2.3 compatibility (no sorted())
        dirs.sort()
        files.sort()
        
        # Determine depth
        path = root[start_len:]
        level = path.count(os.sep)
        
        indent = " " * 4 * level
        
        # Don't print the root folder name again, just its contents
        if level > 0:
            tree_str += "%s|-- %s/\n" % (indent, os.path.basename(root))
            subindent = " " * 4 * (level + 1)
        else:
            subindent = ""
        
        # Filter out any dot files
        for f in files:
            if f.startswith("."): 
                continue
            tree_str += "%s|-- %s\n" % (subindent, f)
            
    return tree_str

def print_tree_section(kext_path):
    """
    Prints the directory tree structure.
    """
    print("\nTree:")
    print(generate_tree(kext_path))

def print_iokit_personalities(info_dict):
    """
    Pretty-prints the IOKitPersonalities dictionary with ID lookup.
    """
    if not info_dict:
        return

    personalities = info_dict.get("IOKitPersonalities", {})
    if not personalities or not hasattr(personalities, 'keys'):
        return

    print("\nIOKitPersonalities:")
    
    p_names = list(personalities.keys())
    p_names.sort()

    for p_name in p_names:
        print("  %s:" % p_name)
        p_data = personalities[p_name]
        
        if hasattr(p_data, 'keys'):
            prop_keys = list(p_data.keys())
            prop_keys.sort()
            
            for key in prop_keys:
                val = p_data[key]
                if key in ["IOPCIMatch", "IOPCIPrimaryMatch", "IOPCISecondaryMatch", 
                           "IONameMatch", "IOPCIClassMatch"]:
                    print("    %s:" % key)
                    
                    if isinstance(val, list):
                        val_list = val
                    else:
                        val_list = [val]
                        
                    for v in val_list:
                        v_str = str(v)
                        if " " in v_str and not v_str.startswith("pci"): 
                            # Handle space-separated 0x lists, but avoid breaking pci names if they ever had spaces
                            sub_vals = v_str.split(" ")
                            for sv in sub_vals:
                                if sv.strip():
                                    print("      - %s" % demangle_match_string(sv))
                        else:
                            print("      - %s" % demangle_match_string(v_str))
                            
                else:
                    print("    %s: %s" % (key, val))
        else:
            print("    %s" % p_data)

def parse_plist_xml(xml_content):
    """
    Cross-version plist parsing.
    Python 2.3 has readPlistFromString (str).
    Python 3.x has loads (bytes), and removed readPlistFromString.
    """
    try:
        # Python 3 check
        if sys.version_info[0] >= 3:
            # os.popen returns string, but loads expects bytes in Py3
            if isinstance(xml_content, str):
                xml_content = xml_content.encode('utf-8')
            return plistlib.loads(xml_content)
        else:
            # Python 2.3 - 2.7(?)
            return plistlib.readPlistFromString(xml_content)
    except Exception:
        # Compatibility fallback for very old python or malformed data
        return {}

def load_plist_file(plist_path):
    import tempfile
    verbose = '-v' in sys.argv or '--verbose' in sys.argv
    
    # Helper to attempt read with available API
    def try_read(path):
        if hasattr(plistlib, 'readPlist'):
            return plistlib.readPlist(path)
        
        # Python 2.3 Legacy: Use PlistParser directly
        # readPlist didn't exist yet, we must mimic it: open -> parse
        if hasattr(plistlib, 'PlistParser'):
            try:
                p = plistlib.PlistParser()
                # PlistParser.parse expects a file object, not a path
                f = open(path, 'r')
                try:
                    return p.parse(f)
                finally:
                    f.close()
            except Exception:
                # Fallback, try the old Plist class interface if Parser fails
                if verbose: print("[DEBUG] PlistParser failed: %s" % str(sys.exc_info()[1]))
                pass

        # Python 2.3, try Plist class (older wrapper)
        if hasattr(plistlib, 'Plist'):
            try:
                p = plistlib.Plist()
                if hasattr(p, 'parse'):
                    return p.parse(path)
            except:
                pass
        
        # Python 3
        if sys.version_info[0] >= 3:
            f = open(path, 'rb')
            try:
                return plistlib.load(f)
            finally:
                f.close()
                
        raise AttributeError("No compatible plistlib parser found.")

    # Native read
    try:
        if verbose: print("[DEBUG] Trying native read on: %s" % plist_path)
        return try_read(plist_path)
    except Exception:
        if verbose: print("[DEBUG] Native read failed. Reason: %s" % str(sys.exc_info()[1]))
        pass

    # plutil conversion
    try:
        tmp_fd, tmp_name = tempfile.mkstemp(suffix=".plist")
        os.close(tmp_fd)
    except:
        return None

    try:
        try:
            # Tiger: plutil prefers overwriting existing file
            cmd = '/usr/bin/plutil -convert xml1 -o "%s" "%s"' % (tmp_name, plist_path)
            if verbose: print("[DEBUG] Running: %s" % cmd)
            
            os.system(cmd)
            if os.path.exists(tmp_name) and os.path.getsize(tmp_name) > 0:
                if verbose: print("[DEBUG] Reading converted temp file...")
                return try_read(tmp_name)
            else:
                if verbose: print("[DEBUG] Error: Temp file is empty or missing.")
        except Exception:
            if verbose: print("[DEBUG] Conversion read failed: %s" % str(sys.exc_info()[1]))
            pass
    finally:
        if os.path.exists(tmp_name):
            try:
                os.remove(tmp_name)
            except:
                pass
            
    return None

def get_info_plist(kext_path):
    verbose = '-v' in sys.argv or '--verbose' in sys.argv
    
    kext_path = kext_path.rstrip(os.sep)
    plist_path = os.path.join(kext_path, "Contents", "Info.plist")
    if not os.path.exists(plist_path):
        plist_path = os.path.join(kext_path, "Info.plist")
        if not os.path.exists(plist_path):
            return None

    data = load_plist_file(plist_path)
    
    # Validation & Conversion
    if isinstance(data, dict):
        return data
    
    # Handle Python 2.3 plistlib instances (UserDict-like objects)
    if data is not None:
        if verbose: print("[DEBUG] Converting %s to dict" % type(data))
        try:
            # Attempt to cast mapping/UserDict to standard dict
            return dict(data)
        except:
            if verbose: print("[DEBUG] Conversion failed.")
            pass
            
    return None

def basic_overview(kext_path):
    kext_name = os.path.basename(kext_path)
    print("\n%s" % kext_name)
    print("-" * len(kext_name))
    info_dict = get_info_plist(kext_path)
    
    bundle_id = "Unknown"
    bundle_ver = "Unknown"
    bundle_exec = "Unknown"
    bundle_cpy = "Unknown"
    bundle_min_os = "Unknown"
    bundle_libs = []
    
    if info_dict:
        bundle_id = info_dict.get("CFBundleIdentifier", "Unknown")
        bundle_ver = info_dict.get("CFBundleShortVersionString", 
                        info_dict.get("CFBundleVersion", "Unknown"))
        bundle_exec = info_dict.get("CFBundleExecutable", "Unknown")
        bundle_cpy = info_dict.get("NSHumanReadableCopyright", "Unknown")
        bundle_min_os = info_dict.get("LSMinimumSystemVersion", "Unknown")
        
        libs = info_dict.get("OSBundleLibraries", {})
        # Handle plistlib.Dict from Python 2.3 if it wasn't fully converted
        if hasattr(libs, 'keys'): 
            bundle_libs = list(libs.keys())
            bundle_libs.sort()
    
    def safe_utf8(s):
        if sys.version_info[0] < 3:
            try:
                # In Py2, if it's unicode, encode it to utf-8 bytes for printing
                if isinstance(s, unicode):
                    return s.encode('utf-8', 'ignore')
            except:
                pass
        return s

    print("Executable:  %s" % safe_utf8(bundle_exec))
    print("BundleID:    %s" % safe_utf8(bundle_id))
    print("Version:     %s" % safe_utf8(bundle_ver))
    print("Minimum OS:  %s" % safe_utf8(bundle_min_os))
    print("Copyright:   %s" % safe_utf8(bundle_cpy))
    
    contents_path = os.path.join(kext_path, "Contents")
    found_dirs = []
    found_binaries = []
    found_plugins = []
    
    if os.path.exists(contents_path):
        for item in os.listdir(contents_path):
            item_path = os.path.join(contents_path, item)
            if os.path.isdir(item_path):
                found_dirs.append(item)
                
                if item == "PlugIns":
                    for plugin in os.listdir(item_path):
                        if plugin.endswith(".kext") or plugin.endswith(".bundle"):
                            found_plugins.append(plugin)
                            
                if item == "MacOS":
                    for binary in os.listdir(item_path):
                        if not binary.startswith("."): 
                            bin_full_path = os.path.join(item_path, binary)
                            try:
                                size = os.path.getsize(bin_full_path)
                                if size < 1048576: 
                                    size_str = "%.1fKB" % (size / 1024.0)
                                else:
                                    size_str = "%.1fMB" % (size / 1048576.0)
                                found_binaries.append("%s (%s)" % (binary, size_str))
                            except:
                                found_binaries.append(binary)
    else:
        for item in os.listdir(kext_path):
            if os.path.isdir(os.path.join(kext_path, item)):
                found_dirs.append(item)

    print("Directories: %s" % (", ".join(found_dirs) or "None"))
    print("Binaries:    %s" % (", ".join(found_binaries) or "None"))
    print("Plug-ins:    %s" % (", ".join(found_plugins) or "None"))
    
    if bundle_libs:
        print("Libraries:")
        for lib in bundle_libs:
            print("  - %s" % safe_utf8(lib))

    ver_path = os.path.join(kext_path, "Contents", "version.plist")
    if not os.path.exists(ver_path):
        ver_path = os.path.join(kext_path, "version.plist")
        
    if os.path.exists(ver_path):
        ver_dict = load_plist_file(ver_path)
        # Convert 2.3 instance if needed
        if ver_dict and hasattr(ver_dict, 'keys') and not isinstance(ver_dict, dict):
            try: ver_dict = dict(ver_dict)
            except: pass
        
        if ver_dict:
            print("\nVersion Info:")
            v_keys = list(ver_dict.keys())
            v_keys.sort()
            for k in v_keys:
                # Keys and values might also be unicode
                val = ver_dict[k]
                print("  %s: %s" % (safe_utf8(k), safe_utf8(val)))
        
    if info_dict:
        print_iokit_personalities(info_dict)

def main():
    clear_screen()

    if len(sys.argv) < 2 or '-h' in sys.argv or '--help' in sys.argv:
        print_usage()
        sys.exit(0)
    target_path = sys.argv[-1]
    
    # Check if the last argument looks like a kext or bundle
    # In the future, i'll be changing this to work with .plugin's but not rn
    lower_target = target_path.lower()
    if not (lower_target.endswith('.kext') or lower_target.endswith('.bundle') or lower_target.endswith('.kext/') or lower_target.endswith('.bundle/')):
        print("Error: Target must be a .kext or .bundle file.")
        print_usage()
        sys.exit(1)
        
    target_path = target_path.rstrip(os.sep)
    if not os.path.exists(target_path):
        print("Error: Path not found: %s" % target_path)
        sys.exit(1)
    
    ensure_dbs_loaded()
    print("[*] Analyzing: %s..." % target_path)
    
    if '-d' in sys.argv or '--dump' in sys.argv:
        info_dict = get_info_plist(target_path)
        if info_dict:
            print("\nInfo.plist Raw Dump:")
            print("-" * 20)
            pprint.pprint(info_dict)
            print("-" * 20)
        else:
            print("\nError: Could not load Info.plist.")
            print("Tip: Use -v to see debug output.")
        
        sys.exit(0)
    
    basic_overview(target_path)
    print_tree_section(target_path)

if __name__ == "__main__":
    main()