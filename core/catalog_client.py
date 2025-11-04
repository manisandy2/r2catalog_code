import boto3
from botocore.client import Config
from pyiceberg.catalog.rest import RestCatalog
import logging
from fastapi import HTTPException
import mysql.connector
from dotenv import load_dotenv
import os
from mysql.connector import Error

load_dotenv(".env")
logger = logging.getLogger(__name__)


class Creds:
    def __init__(self):
        self.CATALOG_URI = os.getenv("CATALOG_URI")
        self.WAREHOUSE = os.getenv("WAREHOUSE")
        self.TOKEN = os.getenv("TOKEN")
        self.CATALOG_NAME = os.getenv("CATALOG_NAME")


    def catalog_valid(self):
        if not all([self.CATALOG_URI, self.WAREHOUSE, self.TOKEN]):
            raise ValueError("Missing environment variables. Please check CATALOG_URI, WAREHOUSE, or TOKEN.")

        return RestCatalog(
            name=self.CATALOG_NAME,
            warehouse=self.WAREHOUSE,
            uri=self.CATALOG_URI,
            token=self.TOKEN
        )
def get_catalog_client():
    try:
        return Creds().catalog_valid()
    except Exception as e:
        logger.error(f"Failed to initialize Iceberg catalog client: {e}")
        raise HTTPException(status_code=500, detail=f"Cloudflare R2 client initialization failed: {e}")


async def mysql_connect():
    print("Connecting to MySQL database...")
    print(os.getenv("HOST"))
    print(os.getenv("MYSQL_USER"))

    try:
        conn = mysql.connector.connect(
            host=os.getenv("HOST"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("PASSWORD"),
            database=os.getenv("DATABASE"),
            port=3306
        )
        if conn.is_connected():
            print("✅ MySQL connection established")
            return conn
        else:
            raise ConnectionError("❌ MySQL connection could not be established")
    except Error as e:
        print(f"❌ Error connecting to MySQL: {e}")
        return None


class MysqlCatalog:
    def __init__(self):
        self.conn = mysql_connect()
        # self.cursor = self.conn.cursor()
        self.cursor = self.conn.cursor(dictionary=True)



    def get_count(self,table_name:str):
        self.cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        # print("Count :",self.cursor.fetchone()["COUNT(*)"])
        # print(self.cursor.fetchone()["COUNT(*)"])
        return self.cursor.fetchone()["COUNT(*)"]

    def get_describe(self,table_name:str):

        self.cursor.execute(f"DESCRIBE {table_name}")
        # print("Describe:",self.cursor.fetchall())
        # return self.cursor.fetchall()
        result = self.cursor.fetchall()
        # print("Describe:", result)
        return result

    def get_range(self,table_name:str, start: int, end: int):

        self.cursor.execute(f"SELECT * FROM {table_name} LIMIT {start}, {end - start}")
        return self.cursor.fetchall()

    def get_range_ph_bi(self, table_name: str, start: int, end: int):

        try:
            # self.cursor.execute(f"USE {dbname};")
            query = f"""
                SELECT
                    pri_id,
                    store_code__c,
                    Branch_Name__c,
                    customer_mobile__c,
                    Customer_Name__c,
                    Bill_No__c,
                    Bill_Date__c,
                    Invoice_Date__c,
                    Invoice_Amount__c,
                    bill_status__c,
                    bill_transaction_no__c,
                    Item_Code__c,
                    Item_Name__c,
                    bill_tax__c,
                    bill_grand_total__c,
                    CreatedDate

                FROM {table_name}
                ORDER BY pri_id ASC
                LIMIT %s, %s
            """


            self.cursor.execute(query, (start, end - start))
            return self.cursor.fetchall()
        except Exception as e:
            print(f"MySQL fetch error in get_range_ph_bi: {e}")
            return []

    def close(self):
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()


class CloudflareR2Creds:
    def __init__(self):
        self.ACCOUNT_ID = os.getenv("ACCOUNT_ID")
        self.ACCESS_KEY_ID = os.getenv("ACCESS_KEY_ID")
        self.SECRET_ACCESS_KEY = os.getenv("SECRET_ACCESS_KEY")
        self.BUCKET_NAME = os.getenv("BUCKET_NAME")
        self.ENDPOINT = os.getenv("ENDPOINT")
        self.client = None



    def get_client(self):
        if not self.client:
            if not all([self.ACCESS_KEY_ID, self.SECRET_ACCESS_KEY, self.ENDPOINT]):
                raise ValueError("Missing Cloudflare R2 environment variables.")
        self.client = boto3.client(
            "s3",
            endpoint_url=self.ENDPOINT,
            aws_access_key_id=self.ACCESS_KEY_ID,
            aws_secret_access_key=self.SECRET_ACCESS_KEY,
            config=Config(signature_version="s3v4"),
            region_name="auto"
        )
        return self.client

def get_r2_client():
    try:
        return CloudflareR2Creds().get_client()
    except Exception as e:
        logger.error(f"Failed to initialize R2 client: {e}")
        raise HTTPException(status_code=500, detail="Cloudflare R2 client initialization failed")


