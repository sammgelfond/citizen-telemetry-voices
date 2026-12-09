# Third-party notices

Citizen Telemetry Voices uses the software and models below. Each keeps its own license.

## Downloaded at first start

| Component | License | Source |
| --- | --- | --- |
| Kokoro-82M v1.0 model and voices (ONNX export) | Apache-2.0 | [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), files from [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) |

## Python packages

| Package | License |
| --- | --- |
| [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | MIT |
| [phonemizer-fork](https://github.com/thewh1teagle/phonemizer-fork) | GPL-3.0 |
| [espeakng-loader](https://github.com/thewh1teagle/espeakng-loader), with the [espeak-ng](https://github.com/espeak-ng/espeak-ng) library and data | GPL-3.0 (espeak-ng; the loader states no license of its own) |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | MIT |
| [NumPy](https://numpy.org) | BSD-3-Clause |
| [soundfile](https://github.com/bastibe/python-soundfile), with [libsndfile](https://github.com/libsndfile/libsndfile) | BSD-3-Clause (soundfile), LGPL-2.1 (libsndfile) |
| [pywebview](https://pywebview.flowrl.com) | BSD-3-Clause |
| [pythonnet](https://github.com/pythonnet/pythonnet) | MIT |

They also pull in smaller packages (colorlog, segments, csvw and others) under MIT, BSD or Apache-2.0 licenses; each package's license file is in its folder under `.venv\Lib\site-packages`.

## Other

- The window uses Windows' own Bahnschrift and Cascadia Code fonts; none are bundled.
- Star Citizen is a trademark of Cloud Imperium Rights LLC. This tool is not affiliated with Cloud Imperium Games.
