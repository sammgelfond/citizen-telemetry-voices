# Third-party notices

Citizen Telemetry Voices uses the software and models below. Each keeps its own license.

## Downloaded at first start

| Component | License | Source |
| --- | --- | --- |
| Kokoro-82M v1.0 model and voices (ONNX export) | Apache-2.0 | [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), files from [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) |

## Included in CitizenTelemetryVoices.exe (and used from the source files)

The packaged tool carries each license file in its `licenses` folder. From the source files,
each package's license is in its folder under `.venv\Lib\site-packages`.

| Component | License |
| --- | --- |
| [Python](https://www.python.org) | PSF License |
| [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | MIT |
| [phonemizer-fork](https://github.com/thewh1teagle/phonemizer-fork) | GPL-3.0 |
| [espeakng-loader](https://github.com/thewh1teagle/espeakng-loader), with the [espeak-ng](https://github.com/espeak-ng/espeak-ng) library and data | GPL-3.0 (espeak-ng; the loader states no license of its own) |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | MIT |
| [FlatBuffers](https://github.com/google/flatbuffers) | Apache-2.0 (its wheel ships no license file) |
| [protobuf](https://github.com/protocolbuffers/protobuf) | BSD-3-Clause |
| [NumPy](https://numpy.org) | BSD-3-Clause |
| [soundfile](https://github.com/bastibe/python-soundfile), with [libsndfile](https://github.com/libsndfile/libsndfile) | BSD-3-Clause (soundfile), LGPL-2.1 (libsndfile) |
| [pywebview](https://pywebview.flowrl.com), with the Microsoft WebView2 SDK DLLs | BSD-3-Clause (pywebview), BSD-3-Clause (WebView2 SDK) |
| [pythonnet](https://github.com/pythonnet/pythonnet), clr_loader | MIT |
| [proxy_tools](https://github.com/jtushman/proxy_tools) | MIT (its wheel ships no license file) |

They also pull in smaller packages (attrs, babel, colorlog, csvw, segments, rdflib, regex,
jsonschema and others) under MIT, BSD, Apache-2.0 or similar licenses; their files are in the same
places.

### Source code

Citizen Telemetry Voices is GPL-3.0: its full source code is on
[GitHub](https://github.com/sammgelfond/citizen-telemetry-voices), each release under its version
tag. The sources of the GPL components are at
[espeak-ng](https://github.com/espeak-ng/espeak-ng),
[espeakng-loader](https://github.com/thewh1teagle/espeakng-loader) and
[phonemizer-fork](https://github.com/thewh1teagle/phonemizer-fork).

## Other

- The window uses Windows' own Bahnschrift and Cascadia Code fonts; none are bundled.
- Star Citizen is a trademark of Cloud Imperium Rights LLC. This tool is not affiliated with Cloud Imperium Games.
