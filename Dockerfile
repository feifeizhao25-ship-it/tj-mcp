FROM python:3.12-slim
RUN pip install --no-cache-dir fastmcp kerykeion "lunar-python>=1.4.8"
WORKDIR /app
COPY server.py bazi.py /app/
EXPOSE 8033
CMD ["python", "server.py"]
