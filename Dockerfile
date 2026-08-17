# Reference environment: MUST match requirements-lock.txt, the certificate's
# environment block, and logs/ENVIRONMENT_*.txt --- the frozen displayed
# numbers were produced under exactly these versions (Python 3.12.3, numpy
# 2.4.4, scipy 1.17.1, pandas 3.0.2). The v14 audit showed a mismatched lock
# reproduces the structure but drifts Monte-Carlo-boundary statistics.
FROM python:3.12.3-slim
WORKDIR /work
COPY requirements-lock.txt /work/requirements-lock.txt
RUN python -m pip install --no-cache-dir -r requirements-lock.txt
COPY . /work
ENV PYTHONPATH=/work/src
CMD ["python", "run_all.py", "verify"]
