import os

# MySQL
MYSQL_HOST = 'localhost'
MYSQL_PORT = 3306
MYSQL_USER = 'dwuser'
MYSQL_PASSWORD = 'dwpassword'
MYSQL_DATABASE = 'ecommerce_dw'
MYSQL_ROOT_PASSWORD = 'secret'

# MongoDB
MONGO_HOST = 'localhost'
MONGO_PORT = 27017
MONGO_DATABASE = 'ecommerce_dw'
MONGO_USER = 'root'
MONGO_PASSWORD = 'secret'

# Cassandra
CASSANDRA_HOST = 'localhost'
CASSANDRA_PORT = 9042
CASSANDRA_KEYSPACE = 'ecommerce_dw'

# Kafka
KAFKA_BOOTSTRAP_SERVERS = 'localhost:29092'

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW_DIR = os.path.join(BASE_DIR, 'data', 'raw')
DATA_CLEANED_DIR = os.path.join(BASE_DIR, 'data', 'cleaned')
DATA_SAMPLE_DIR = os.path.join(BASE_DIR, 'data', 'sample')
