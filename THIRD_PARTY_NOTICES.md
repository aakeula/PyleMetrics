# Third-party notices (development preview)

PyleMetrics bundles third-party code. Full upstream terms apply. This is not a replacement for their licence texts; retain upstream licences and notices in any redistributed bundle. Stage 10 collects actual installed distribution licence files and Python's runtime licence in `licenses`, retaining native NumPy notices. The locally installed Qt wheels include `LicenseRef-Qt-Commercial.txt`; this generic table does not grant rights under LGPL or establish a commercial entitlement for those binaries. Confirm the selected Qt/PDF distribution rights before external redistribution. The development installer is unsigned; no public distribution is performed.

| Component | Licence / source |
|---|---|
| Python | PSF licence; https://www.python.org/psf/license/ |
| Qt / PySide6 / shiboken6 | LGPL-3.0 / GPL / commercial as applicable; https://doc.qt.io/qtforpython-6/licenses.html |
| tzdata | Apache-2.0 for the package and public-domain IANA timezone data; https://github.com/python/tzdata |
| NumPy | BSD-3-Clause with bundled library notices; https://numpy.org/doc/stable/license.html |
| XlsxWriter | BSD-2-Clause; https://xlsxwriter.readthedocs.io/license.html |
| ReportLab | BSD; https://docs.reportlab.com/ |
| Pillow | MIT-CMU and bundled-library terms; https://pillow.readthedocs.io/en/stable/about.html |
| charset-normalizer | MIT; https://github.com/jawah/charset_normalizer |
| PyInstaller | GPL with bootloader exception; https://pyinstaller.org/en/stable/license.html |

Build/test tools in requirements.lock are not application features. Review all transitive and native-library licence obligations before distribution. Use an unmodified dynamically linked Qt bundle. No proprietary reference assets or signatures are bundled.
