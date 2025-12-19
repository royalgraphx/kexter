<p align="center">
  <img src="./assets/kexter-light.png" width="40%" height="40%">
</p>

# Kexter
Carnations' latest tool -- The XNU Kernel Extension Enchanted Reader, dumps information of a kernel extension, allowing quick observation of its properties and defined supported devices.

<br>
<p align="center">
  <img src="./assets/main-menu.png" width="50%" height="50%">
</p>
<br>

# Overview

Basic functionality is currently available to fulfill the requirements of the initial prototype which was reading of a ``.kext`` folder, parsing common entries, displaying them neatly, and basic IOKitPersonality parsing which includes the ability to link a detected dictionary named ``IOPCIMatch``, ``IOPCIPrimaryMatch``, ``IOPCISecondaryMatch``, ``IONameMatch``, and ``IOPCIClassMatch`` against the [The PCI ID Repository](https://pci-ids.ucw.cz/). Preliminary support also exists for detected USB devices against [The USB ID Repository](http://www.linux-usb.org/usb-ids.html). The result from the prototype's goal was something like the example you get below.

<p align="center">
  <img src="./assets/AMDX1000.png" width="80%" height="80%">
</p>

## Features

At the moment, the following features are implemented:

- Tiger to Tahoe Support. Python 2.3+ -> Python 3.9+
- Lightweight imports for no external libraries
- Parsing and creating a basic data dump of a specified kext
- Ability to parse IOKitPersonalities for PCI 0xXXXXXXXX and pciXXXX,XXXX formatted devices
- Pretty-print detected Libraries, Version, Personalities and PCI devices.

With future features planned for:

- Kext-type specific data dumping and pretty-printing. (Network, Graphics, USB, Audio kexts)
- Data exporting as XML or plain-text file.

## How To Use

Begin by ``git clone``'ing the repository where you want to use the program from. You do not need to run Kexter on the actual hardware or OS release of the kernel extension you want to analyse, you can run it on a modern machine and simply extract the ``.kext`` from the OS release you want to analyse.

```
.──────..──────..──────..──────..──────..──────.
│K.──. ││E.──. ││╳.──. ││T.──. ││E.──. ││R.──. │
│ :╱╲: ││ (╲╱) ││ :╱╲: ││ :╱╲: ││ (╲╱) ││ :(): │
│ :╲╱: ││ :╲╱: ││ (__) ││ (__) ││ :╲╱: ││ ()() │
│ '──'K││ '──'E││ '──'╳││ '──'T││ '──'E││ '──'R│
`──────'`──────'`──────'`──────'`──────'`──────'
    

    XNU Kernel Extension Enchanted Reader
    
Usage: kexter.py [options] </path/to/extension.kext>

Options:
  -h, --help       Show this help message
  -v, --verbose    Enable verbose output
  -d, --dump       Dump raw Info.plist content
```

Various examples of usage:

1. Straight-forward run
```bash
python2.3 src/kexter.py /System/Library/Extensions/AMDRadeonX1000.kext
```

2. Dump flag used to view what Kexter is parsing the PLIST as
```bash
python2.3 src/kexter.py -d /System/Library/Extensions/AMDRadeonX1000.kext
```

3. Verbose enabled to view any errors or issues during the run
```bash
python2.3 src/kexter.py -v /System/Library/Extensions/AMDRadeonX1000.kext
```


4. They can of course be combined in any order
```bash
python2.3 src/kexter.py -d -v /System/Library/Extensions/AMDRadeonX1000.kext
python2.3 src/kexter.py -v -d /System/Library/Extensions/AMDRadeonX1000.kext
```

## Example Output

```
[-] Loading ID databases...
[*] Analyzing: /System/Library/Extensions/ATIRadeonX2000.kext...

ATIRadeonX2000.kext
-------------------
Executable:  ATIRadeonX2000
BundleID:    com.apple.ATIRadeonX2000
Version:     1.5.8
Minimum OS:  Unknown
Copyright:   Unknown
Directories: MacOS, PlugIns
Binaries:    ATIRadeonX2000 (837.0KB)
Plug-ins:    None
Libraries:
  - com.apple.iokit.IOGraphicsFamily
  - com.apple.iokit.IONDRVSupport
  - com.apple.iokit.IOPCIFamily
  - com.apple.kernel.iokit
  - com.apple.kpi.bsd
  - com.apple.kpi.iokit
  - com.apple.kpi.libkern
  - com.apple.kpi.mach
  - com.apple.kpi.unsupported

Version Info:
  BuildVersion: 1
  CFBundleShortVersionString: 1.5.8
  CFBundleVersion: 5.0.8
  ProjectName: GraphicsDrivers
  SourceVersion: 50809

IOKitPersonalities:
  ATIRadeonX2000:
    ATIEnableWideBlitSupport: True
    ATIUseTearingWideBlit: False
    CFBundleIdentifier: com.apple.ATIRadeonX2000
    IOClass: ATIRadeonX2000
    IODVDBundleName: ATIRadeonX2000VADriver
    IOMatchCategory: IOAccelerator
    IOPCIMatch:
      - 0x94001002 (Advanced Micro Devices, Inc. [AMD/ATI] R600 [Radeon HD 2900 PRO/XT])
      - 0x94011002 (Advanced Micro Devices, Inc. [AMD/ATI] R600 [Radeon HD 2900 XT])
      - 0x94021002 (Advanced Micro Devices, Inc. [AMD/ATI] Unknown Device)
      - 0x94031002 (Advanced Micro Devices, Inc. [AMD/ATI] R600 [Radeon HD 2900 PRO])
      - 0x95811002 (Advanced Micro Devices, Inc. [AMD/ATI] RV630/M76 [Mobility Radeon HD 2600])
      - 0x95831002 (Advanced Micro Devices, Inc. [AMD/ATI] RV630/M76 [Mobility Radeon HD 2600 XT/2700])
      - 0x95881002 (Advanced Micro Devices, Inc. [AMD/ATI] RV630 XT [Radeon HD 2600 XT])
      - 0x94c81002 (Advanced Micro Devices, Inc. [AMD/ATI] RV610/M74 [Mobility Radeon HD 2400 XT])
      - 0x94c91002 (Advanced Micro Devices, Inc. [AMD/ATI] RV610/M72-S [Mobility Radeon HD 2400])
    IOProviderClass: IOPCIDevice
    IOSourceVersion: 1.5.8.9
    IOVARendererID: 16908288

Tree:
    |-- Contents/
        |-- Info.plist
        |-- PkgInfo
        |-- version.plist
        |-- MacOS/
            |-- ATIRadeonX2000
        |-- PlugIns/

royalgraphxs-computer:~/kexter royalgraphx$
```

## Showcase

<p align="center">
  <img src="./assets/TigerX1000.png" width="90%" height="90%">
</p>

<p align="center">
  <img src="./assets/SeqSerial.png" width="90%" height="90%">
</p>

<br>
<h1 align="center">Special Thanks!</h1>
<br>

[<b>RoyalGraphX</b>](https://github.com/RoyalGraphX) - Lead, testing on Tiger and Sequoia.

[<b>The PCI ID Repository</b>](https://pci-ids.ucw.cz/) - Providing and maintaining an easily digestable and publically available list of data for PCI devices.

[<b>The USB ID Repository</b>](http://www.linux-usb.org/usb-ids.html) - Providing and maintaining an easily digestable and publically available list of data for USB devices.

[<b>Python</b>](https://www.python.org/) - Without them, this project wouldn't be possible :)

<h6 align="center">A big thanks to all contributors and future contributors! ꩓</h6>
