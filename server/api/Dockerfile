FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends nodejs ffmpeg
RUN pip install --no-cache-dir -U "yt-dlp[default]"
COPY app.py /app.py
CMD ["python", "-u", "/app.py"]
