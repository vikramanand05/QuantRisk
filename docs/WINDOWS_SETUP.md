# Windows 11 and PowerShell

Run commands in the checkout root from PowerShell 7. No WSL installation is needed. Install 64-bit CPython 3.12 with pip and venv. If py selects a newer interpreter, pass the full path to setup.ps1 with -Python. Scripts prepend the local virtual environment to PATH, so activation is optional.

~~~powershell
./scripts/setup.ps1
./scripts/download_data.ps1
./scripts/build_cpp.ps1
./scripts/train_models.ps1
./scripts/run_benchmarks.ps1
./scripts/run_tests.ps1
./scripts/start.ps1
~~~

Open [Streamlit](http://127.0.0.1:8502) and [OpenAPI](http://127.0.0.1:8017/docs). For separate terminals pass -Service dashboard or -Service api. SQLite under artifacts is sufficient for local work. Set DATABASE_URL before setup for an existing PostgreSQL database using a postgresql+psycopg URL. Compose reads a separate .env file. Keep it private.

## Native build

Use Visual Studio Installer to add Visual Studio 2022 Build Tools, Desktop development with C++, the x64 MSVC v143 toolset and a current Windows SDK. The Python environment supplies CMake, Ninja and pybind11. CMake locates the interpreter, asks pybind11 for its package path and resolves hash-pinned Eigen and GoogleTest archives. Online access is required on a clean build. Pre-position eigen.zip and googletest.zip in build/deps for offline builds. See cpp/CMakeLists.txt for exact archive URLs and hashes.

The script selects x64 Release and serial MSBuild. The computational loop still uses the MSVC OpenMP 2.0-compatible signed loop form. For runtime DLL issues install the supported Visual C++ x64 redistributable. A successful link alone is insufficient. Require CTest and Python import to pass.

On hosts where Application Control rejects locally compiled binaries, leave controls in place. Use the NumPy path for local modeling and launch the Linux container for the native tests and timing. The benchmark archive is portable JSON. Running the Windows CTest step in that case will report the restriction.

~~~powershell
docker build --target native -t quantrisk-native:local .
docker run --rm --network none -v "${PWD}/artifacts:/app/artifacts" quantrisk-native:local python benchmarks/run.py
.venv/Scripts/python -m pytest -q
~~~
