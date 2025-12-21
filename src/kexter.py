#!/usr/bin/env python
# -*- coding: utf-8 -*-
import plistlib
import struct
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

        Copyright (c) 2025 - Carnations Botanica
    """)
    print("XNU Kernel Extension Enchanted Reader")
    print("Usage: kexter.py [options] </path/to/extension.kext>")
    print("\nOptions:")
    print("  -h, --help       Show this help message")
    print("  -v, --verbose    Enable verbose output")
    print("  -d, --dump       Dump raw Info.plist content")
    print("  -t, --tree       Show directory structure tree")
    print("")

def extract_ascii_strings(file_path, min_len=3):
    s = ""
    try:
        f = open(file_path, "rb")
        try:
            while True:
                chunk = f.read(1024)
                if not chunk:
                    break
                for char in chunk:
                    if isinstance(char, int):
                        val = char
                    else:
                        val = ord(char)
                    
                    if 32 <= val <= 126:
                        s += chr(val)
                    else:
                        if len(s) >= min_len:
                            yield s
                        s = ""
            if len(s) >= min_len:
                yield s
        finally:
            f.close()
    except:
        pass

def load_id_database(file_name):
    db = {}
    script_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    db_path = os.path.join(script_dir, "..", "data", file_name)
    if not os.path.exists(db_path):
        db_path = os.path.join(script_dir, "data", file_name)
        if not os.path.exists(db_path):
            return db

    try:
        f = open(db_path, "r")
        current_vendor = None
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            if not line.startswith("\t"):
                parts = line.strip().split("  ", 1)
                if len(parts) == 2:
                    vid = parts[0].strip()
                    name = parts[1].strip()
                    if len(vid) == 4:
                        current_vendor = vid
                        db[current_vendor] = {'name': name, 'devices': {}}
            elif line.startswith("\t") and not line.startswith("\t\t"):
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
    ensure_dbs_loaded()
    vendor = USB_DB.get(vendor_id.lower())
    if vendor:
        v_name = vendor['name']
        d_name = vendor['devices'].get(device_id.lower(), "Unknown Device")
        return "%s %s" % (v_name, d_name)
    return None

def lookup_pci_name(vendor_id, device_id):
    ensure_dbs_loaded()
    vendor = PCI_DB.get(vendor_id.lower())
    if vendor:
        v_name = vendor['name']
        d_name = vendor['devices'].get(device_id.lower(), "Unknown Device")
        return "%s %s" % (v_name, d_name)
    return None

def demangle_match_string(match_str):
    s = match_str.strip().lower()
    if s.startswith("0x") and len(s) == 10:
        device_hex = s[2:6]
        vendor_hex = s[6:10]
        name = lookup_pci_name(vendor_hex, device_hex) or lookup_usb_name(vendor_hex, device_hex)
        if name:
            return "%s (%s)" % (match_str, name)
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
    tree_str = ""
    start_len = len(startpath.rstrip(os.sep))
    for root, dirs, files in os.walk(startpath):
        dirs.sort()
        files.sort()
        path = root[start_len:]
        level = path.count(os.sep)
        indent = " " * 4 * level
        if level > 0:
            tree_str += "%s|-- %s/\n" % (indent, os.path.basename(root))
            subindent = " " * 4 * (level + 1)
        else:
            subindent = ""
        for f in files:
            if f.startswith("."): continue
            tree_str += "%s|-- %s\n" % (subindent, f)
    return tree_str

def print_tree_section(kext_path):
    print("\nTree:")
    print(generate_tree(kext_path))

def print_iokit_personalities(info_dict):
    """
    Pretty-prints the IOKitPersonalities dictionary with ID lookup.
    Handles special keys like aty_properties, IOPCIMatch, etc.
    Supports nested Modern AMD definitions (Controller -> ATY,Name -> aty_config).
    """
    if not info_dict:
        return

    personalities = info_dict.get("IOKitPersonalities", {})
    if not personalities or not hasattr(personalities, 'keys'):
        return

    print("\nIOKitPersonalities:")
    
    p_names = list(personalities.keys())
    p_names.sort()

    def _print_property(key, val, indent):
        # Match Strings
        if key in ["IOPCIMatch", "IOPCIPrimaryMatch", "IOPCISecondaryMatch", 
                   "IONameMatch", "IOPCIClassMatch"]:
            print("%s%s:" % (indent, key))
            
            if isinstance(val, list):
                val_list = val
            else:
                val_list = [val]
                
            for v in val_list:
                v_str = str(v)
                if " " in v_str and not v_str.startswith("pci"): 
                    sub_vals = v_str.split(" ")
                    for sv in sub_vals:
                        if sv.strip():
                            print("%s  - %s" % (indent, demangle_match_string(sv)))
                else:
                    print("%s  - %s" % (indent, demangle_match_string(v_str)))
        
        # ATI/AMD Properties (Config & Properties)
        elif key in ["aty_properties", "aty_config", "cail_properties", "SWIP_properties"]:
            print("%s%s:" % (indent, key))
            
            # Legacy List of Dicts [{'key': 'Foo', 'value': 1}]
            if isinstance(val, list):
                for item in val:
                    if hasattr(item, 'get'):
                        k = item.get('key')
                        v = item.get('value')
                        if k:
                            print("%s  - %s: %s" % (indent, k, v))
                        else:
                            print("%s  - %s" % (indent, item))
                    else:
                        print("%s  - %s" % (indent, item))
                        
            # Modern Dictionary {'Foo': 1}
            elif hasattr(val, 'keys'):
                sub_keys = list(val.keys())
                sub_keys.sort()
                for sk in sub_keys:
                    print("%s  - %s: %s" % (indent, sk, val[sk]))
            else:
                 print("%s  %s" % (indent, val))
                 
        # Standard Key/Value
        else:
            print("%s%s: %s" % (indent, key, val))


    for p_name in p_names:
        print("  %s:" % p_name)
        p_data = personalities[p_name]
        
        if hasattr(p_data, 'keys'):
            prop_keys = list(p_data.keys())
            prop_keys.sort()
            
            for key in prop_keys:
                val = p_data[key]
                
                # Check for Nested Modern AMD Personalities (e.g. key="ATY,Araguaia", val={...})
                if (key.startswith("ATY,") or key.startswith("AMD,")) and hasattr(val, 'keys'):
                    print("    %s:" % key)
                    sub_keys = list(val.keys())
                    sub_keys.sort()
                    for sk in sub_keys:
                        # Recurse with deeper indentation
                        _print_property(sk, val[sk], indent="      ")
                else:
                    _print_property(key, val, indent="    ")
        else:
            print("    %s" % p_data)

def load_plist_file(plist_path):
    import tempfile
    verbose = '-v' in sys.argv or '--verbose' in sys.argv
    def try_read(path):
        if hasattr(plistlib, 'readPlist'):
            return plistlib.readPlist(path)
        if hasattr(plistlib, 'PlistParser'):
            try:
                p = plistlib.PlistParser()
                f = open(path, 'r')
                try: return p.parse(f)
                finally: f.close()
            except: pass
        if hasattr(plistlib, 'Plist'):
            try:
                p = plistlib.Plist()
                if hasattr(p, 'parse'): return p.parse(path)
            except: pass
        if sys.version_info[0] >= 3:
            f = open(path, 'rb')
            try: return plistlib.load(f)
            finally: f.close()
        raise AttributeError("No compatible plistlib parser found.")

    try:
        if verbose: print("[DEBUG] Trying native read on: %s" % plist_path)
        return try_read(plist_path)
    except Exception:
        pass

    try:
        tmp_fd, tmp_name = tempfile.mkstemp(suffix=".plist")
        os.close(tmp_fd)
    except:
        return None

    try:
        try:
            cmd = '/usr/bin/plutil -convert xml1 -o "%s" "%s"' % (tmp_name, plist_path)
            os.system(cmd)
            if os.path.exists(tmp_name) and os.path.getsize(tmp_name) > 0:
                return try_read(tmp_name)
        except: pass
    finally:
        if os.path.exists(tmp_name):
            try: os.remove(tmp_name)
            except: pass
    return None

def get_info_plist(kext_path):
    verbose = '-v' in sys.argv or '--verbose' in sys.argv

    kext_path = kext_path.rstrip(os.sep)
    plist_path = os.path.join(kext_path, "Contents", "Info.plist")
    if not os.path.exists(plist_path):
        plist_path = os.path.join(kext_path, "Info.plist")
        if not os.path.exists(plist_path): return None
    data = load_plist_file(plist_path)
    if isinstance(data, dict): return data
    if data is not None:
        try: return dict(data)
        except: pass
    return None

def get_i386_slice_offset(binary_path):
    """
    Parses Mach-O headers to find the offset of the i386 slice in a Universal Binary.
    Returns (offset, size, arch_name).
    """
    try:
        f = open(binary_path, "rb")
        magic = f.read(4)
        f.seek(0)
        
        # Universal Binary Magic (0xCAFEBABE)
        if magic == b'\xca\xfe\xba\xbe':
            # Big Endian (PPC/Universal standard)
            header = f.read(8) # Magic(4) + Count(4)
            count = struct.unpack(">I", header[4:8])[0]
            
            for i in range(count):
                # Arch struct: Type(4), Subtype(4), Offset(4), Size(4), Align(4)
                chunk = f.read(20)
                cpu_type, cpu_subtype, offset, size, align = struct.unpack(">IIIII", chunk)
                
                # CPU_TYPE_X86 = 7
                if cpu_type == 7:
                    f.close()
                    return (offset, size, "i386")
                
                # CPU_TYPE_POWERPC = 18
                if cpu_type == 18:
                    # Keep looking for intel, but remember ppc exist
                    pass
            
            f.close()
            return (0, 0, "Universal-NoIntel") # Should verify this logic
            
        # Thin Binary Magic (Intel Little Endian: 0xCEFAEDFE -> FEEDFACE reversed)
        elif magic == b'\xce\xfa\xed\xfe':
             f.close()
             return (0, os.path.getsize(binary_path), "i386")
        
        # Thin Binary Magic (PPC Big Endian: 0xFEEDFACE)
        elif magic == b'\xfe\xed\xfa\xce':
             f.close()
             return (0, os.path.getsize(binary_path), "ppc")
             
        f.close()
    except:
        pass
    return (0, 0, "Unknown")

def heuristic_connector_scan(file_path, offset, size):
    """
    Scans a binary blob for ATI Connector Table patterns.
    Pattern (x86): 16 bytes per connector.
    Start with Type (4 bytes):
      02 00 00 00 (LVDS)
      04 00 00 00 (DVI)
      10 00 00 00 (VGA)
      00 08 00 00 (HDMI)
    """
    CONNECTOR_TYPES = {
        b'\x02\x00\x00\x00': 'LVDS',
        b'\x04\x00\x00\x00': 'DVI', # DDVI/SDVI distinction relies on flags
        b'\x10\x00\x00\x00': 'VGA',
        b'\x00\x08\x00\x00': 'HDMI',
        b'\x00\x04\x00\x00': 'DP'
    }
    
    results = []
    
    try:
        f = open(file_path, "rb")
        f.seek(offset)
        data = f.read(size if size > 0 else 1024*1024*10) # Read chunk
        f.close()
        
        i = 0
        while i < len(data) - 32: # Need at least 2 connectors (32 bytes)
            chunk1 = data[i:i+4]
            chunk2 = data[i+16:i+20] # Next connector type
            
            if chunk1 in CONNECTOR_TYPES and chunk2 in CONNECTOR_TYPES:
                # Potential Table Found!
                # Heuristic: verify they aren't just random data bytes.
                # Usually connectors are packed.
                
                table_offset = offset + i
                connectors = []
                
                # Consume until valid types stop
                j = i
                while j < len(data) - 16:
                    ctype = data[j:j+4]
                    if ctype in CONNECTOR_TYPES:
                        raw = data[j:j+16]
                        hex_str = ""
                        for b in raw:
                            if isinstance(b, int): val = b
                            else: val = ord(b)
                            hex_str += "%02X" % val
                        
                        connectors.append((CONNECTOR_TYPES[ctype], hex_str))
                        j += 16
                    else:
                        break
                
                # Ignore single matches (noise), require at least 2
                if len(connectors) >= 2:
                    results.append((table_offset, connectors))
                    i = j # Skip past this table
                else:
                    i += 4
            else:
                i += 4
    except:
        pass
        
    return results

def analyze_ati_connectors(kext_path, binary_path):
    verbose = '-v' in sys.argv or '--verbose' in sys.argv
    print("\nConnector Analysis (Legacy ATI/AMD):")
    print("-" * 32)
    
    # Determine Architecture & Slice
    offset, size, arch = get_i386_slice_offset(binary_path)
    if verbose: print("[DEBUG] Binary Arch: %s (Offset: %d, Size: %d)" % (arch, offset, size))
    
    if arch == "ppc":
        print("  [!] PPC Binary Detected. Cannot analyze x86 connectors.")
        return
        
    if arch == "Universal-NoIntel":
        print("  [!] Universal Binary contains no i386 slice.")
        return

    # Try otool (Symbolic Analysis)
    found_symbols = False
    if os.path.exists("/usr/bin/otool"):
        try:
            cmd = '/usr/bin/otool -arch i386 -tV "%s"' % binary_path
            if verbose: print("[DEBUG] Running: %s" % cmd)
            fp = os.popen(cmd)
            lines = fp.readlines()
            fp.close()
            
            if lines:
                for line in lines:
                    if "Info10createInfo" in line:
                        found_symbols = True
                        break
                if not found_symbols and verbose:
                    print("[DEBUG] otool symbols missing. Switching to Heuristic Scan.")
        except:
            pass

    # Heuristic Scan (Fallback)
    if not found_symbols:
        tables = heuristic_connector_scan(binary_path, offset, size)
        
        if tables:
            print("  [+] Heuristic Scan found %d connector table(s):" % len(tables))
            for idx, (tbl_offset, conns) in enumerate(tables):
                print("\n  Table %d @ Offset 0x%X (Raw File Offset)" % (idx+1, tbl_offset))
                for c_idx, (c_type, c_hex) in enumerate(conns):
                    print("    - Port %d: %s (%s)" % (c_idx+1, c_type, c_hex))
        else:
            print("  [-] No connector tables found via pattern match.")

def analyze_graphics_kext(kext_path, info_dict):
    if not info_dict: return
    is_graphics = False
    driver_type = "Generic"
    personalities = info_dict.get("IOKitPersonalities", {})
    plist_personalities = []

    bid = info_dict.get("CFBundleIdentifier", "").lower()
    if "graphics" in bid or "framebuffer" in bid or "display" in bid or "amd" in bid or "ati" in bid or "aty" in bid or "nvidia" in bid or "geforce" in bid:
        is_graphics = True

    if hasattr(personalities, 'keys'):
        for p_name in personalities.keys():
            display_name = p_name
            if p_name.startswith("ATY,") or p_name.startswith("AMD,"):
                if "," in p_name: display_name = p_name.split(",")[1]
            plist_personalities.append(display_name)
            p_data = personalities[p_name]
            
            if hasattr(p_data, 'keys'):
                for sub_key in p_data.keys():
                    if sub_key.startswith("ATY,") or sub_key.startswith("AMD,"):
                         if "," in sub_key:
                             sub_name = sub_key.split(",")[1]
                             plist_personalities.append(sub_name)
                             is_graphics = True
                             if driver_type == "Generic": driver_type = "Framebuffer Controller (Modern)"
            
            if hasattr(p_data, 'get'):
                name_match = p_data.get("IONameMatch", "")
                if name_match:
                    if isinstance(name_match, list):
                        for nm in name_match:
                            if "ATY," in str(nm) or "AMD," in str(nm): plist_personalities.append(str(nm).split(",")[1])
                    elif "ATY," in str(name_match) or "AMD," in str(name_match):
                        plist_personalities.append(str(name_match).split(",")[1])

                io_class = p_data.get("IOClass", "")
                match_cat = p_data.get("IOMatchCategory", "")
                if "Framebuffer" in io_class or "IODisplay" in match_cat or "IOFramebuffer" in match_cat:
                    is_graphics = True
                    if driver_type == "Generic": driver_type = "Framebuffer Controller"
                if "Accelerator" in io_class or "IOAccelerator" in match_cat:
                    is_graphics = True
                    if driver_type == "Generic": driver_type = "3D Accelerator"

    plugins_dir = os.path.join(kext_path, "Contents", "PlugIns")
    found_plugins = []
    if os.path.exists(plugins_dir):
        for item in os.listdir(plugins_dir):
            if item.lower().startswith("aty") or item.lower().startswith("amd"):
                found_plugins.append(item)
                is_graphics = True
                if driver_type == "Generic": driver_type = "Controller Container"

    if not is_graphics: return

    print("\nGraphics Analysis:")
    print("-" * 18)
    print("Type: %s detected" % driver_type)
    
    if found_plugins:
        print("\nEmbedded Framebuffer Drivers (PlugIns):")
        found_plugins.sort()
        line = ""
        for name in found_plugins:
            clean_name = name.replace(".kext", "").replace(".bundle", "")
            if len(line) + len(clean_name) > 60:
                print("  " + line)
                line = ""
            line += clean_name + ", "
        if line: print("  " + line.rstrip(", "))

    if plist_personalities:
        print("\nPersonalities defined in Info.plist:")
        unique_list = []
        seen = {}
        for m in plist_personalities:
            if m not in seen:
                unique_list.append(m)
                seen[m] = True
        unique_list.sort()
        line = ""
        for name in unique_list:
            if len(line) + len(name) > 60:
                print("  " + line)
                line = ""
            line += name + ", "
        if line: print("  " + line.rstrip(", "))

    exec_name = info_dict.get("CFBundleExecutable")
    if exec_name:
        bin_path = os.path.join(kext_path, "Contents", "MacOS", exec_name)
        if not os.path.exists(bin_path): bin_path = os.path.join(kext_path, exec_name)
        
        if os.path.exists(bin_path) and ("amd" in bid or "ati" in bid or "aty" in bid or "rad" in bid):
             if driver_type != "Controller Container":
                 analyze_ati_connectors(kext_path, bin_path)
                 
                 if not plist_personalities:
                     print("\nString Scan (Potential Personalities):")
                     possible_names = []
                     try:
                         for s in extract_ascii_strings(bin_path, min_len=3):
                             if s[0].isupper() and s.isalpha():
                                 if s not in ["MacOS", "Info", "dict", "string", "array", "data", "true", "false", "kext"]:
                                     possible_names.append(s)
                         unique_names = []
                         seen = {}
                         for name in possible_names:
                             if name not in seen:
                                 unique_names.append(name)
                                 seen[name] = True
                         if unique_names:
                             unique_names.sort()
                             line = ""
                             for name in unique_names:
                                 if len(line) + len(name) > 60:
                                     print("  " + line)
                                     line = ""
                                 line += name + ", "
                             if line: print("  " + line.rstrip(", "))
                     except: pass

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
        if hasattr(libs, 'keys'): 
            bundle_libs = list(libs.keys())
            bundle_libs.sort()
    
    def safe_utf8(s):
        if sys.version_info[0] < 3:
            try:
                if isinstance(s, unicode): return s.encode('utf-8', 'ignore')
            except: pass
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
        for lib in bundle_libs: print("  - %s" % safe_utf8(lib))

    ver_path = os.path.join(kext_path, "Contents", "version.plist")
    if not os.path.exists(ver_path): ver_path = os.path.join(kext_path, "version.plist")
    if os.path.exists(ver_path):
        ver_dict = load_plist_file(ver_path)
        if ver_dict and hasattr(ver_dict, 'keys') and not isinstance(ver_dict, dict):
            try: ver_dict = dict(ver_dict)
            except: pass
        if ver_dict:
            print("\nVersion Info:")
            v_keys = list(ver_dict.keys())
            v_keys.sort()
            for k in v_keys:
                val = ver_dict[k]
                print("  %s: %s" % (safe_utf8(k), safe_utf8(val)))
        
    if info_dict: print_iokit_personalities(info_dict)

def main():
    clear_screen()
    if len(sys.argv) < 2 or '-h' in sys.argv or '--help' in sys.argv:
        print_usage()
        sys.exit(0)
    target_path = sys.argv[-1]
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
    info_dict = get_info_plist(target_path)
    analyze_graphics_kext(target_path, info_dict)
    if '-t' in sys.argv or '--tree' in sys.argv:
        print_tree_section(target_path)

if __name__ == "__main__":
    main()