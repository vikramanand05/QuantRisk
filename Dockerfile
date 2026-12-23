FROM python:3.12-slim AS native
ENV PYTHONPATH=/app/src:/app OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends g++ make ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -c requirements.txt numpy scipy pandas pybind11 cmake ninja psutil pytest
COPY cpp cpp
COPY build/deps/ build/deps/
RUN cmake -S cpp -B build -GNinja -DCMAKE_BUILD_TYPE=Release && cmake --build build -j 3 && ctest --test-dir build --output-on-failure && cmake --install build --prefix /app/src
COPY src src
COPY benchmarks benchmarks
COPY tests tests
RUN python -m pytest -q tests/integration/test_native.py tests/statistical/test_engine.py tests/unit/test_risk.py
FROM native AS workstation
RUN sed "s/^xgboost==/xgboost-cpu==/" requirements.txt > /tmp/cpu.txt && pip install --no-cache-dir -r /tmp/cpu.txt && pip check
COPY . .
CMD ["python","-m","streamlit","run","apps/dashboard/app.py","--server.address=0.0.0.0"]

