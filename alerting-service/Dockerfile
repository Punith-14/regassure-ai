FROM python:3.10-slim
WORKDIR /code
COPY ./requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt
COPY ./app /code/app
# Run the model training script during the image build process.
# This creates the .joblib model file that the consumer will use.
RUN python /code/app/train_model.py

# The command to run the consumer remains the same.
CMD ["python", "-u", "app/consumer.py"]