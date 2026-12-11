import gosundpy
import json
import logging

from .base import Provider, Device

logger = logging.getLogger(__name__)

class TuyaProvider(Provider):

    def __init__(self, username, password, access_id, access_key,
            status_cache_seconds=None, timeout=None, token_store=None):
        self.tuya = gosundpy.Gosund(username, password, access_id, access_key,
                status_cache_seconds=status_cache_seconds, timeout=timeout,
                token_store=token_store)

    def get_device(self, device_id, device_name, device_description):
        device = self.tuya.get_device(device_id)
        return TuyaDevice(device, device_name, device_description)

class S3TokenStore(object):
    # Keeps the Tuya token in an S3 object. Every client that uses the object
    # shares one token, so that they do not cancel each other's token.

    def __init__(self, bucket, key):
        self.bucket = bucket
        self.key = key

    def load(self):
        import boto3
        resp = boto3.client('s3').get_object(Bucket=self.bucket, Key=self.key)
        return json.loads(resp['Body'].read())

    def save(self, token):
        import boto3
        boto3.client('s3').put_object(Bucket=self.bucket, Key=self.key,
                Body=json.dumps(token))

class TuyaDevice(Device):

    def turn_on(self):
        self.device.turn_on()
        logger.debug('device "%s" turned on', self.name)

    def turn_off(self):
        self.device.turn_off()
        logger.debug('device "%s" turned off', self.name)

    def switch(self):
        self.device.switch()
        logger.debug('device "%s" switched', self.name)

    def current_temperature(self):
        return self.device.get_temperature()
