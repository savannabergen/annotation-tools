from flask import Flask, jsonify, request
import os
from dotenv import load_dotenv
import psycopg2
from werkzeug.utils import secure_filename
import json
from flask_cors import CORS
app = Flask(__name__)
CORS(app)
# Database connection settings
load_dotenv()
DB_HOST = os.getenv('DB_HOST')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
# Create a connection to the database
conn = psycopg2.connect(
    host=DB_HOST,
    database=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD
)
# Create a cursor object
cur = conn.cursor()
# Create the annotations table if it doesn't exist
cur.execute('''
    CREATE TABLE IF NOT EXISTS annotations (
        id SERIAL PRIMARY KEY,
        image_name VARCHAR(255) NOT NULL,
        class_name VARCHAR(255) NOT NULL,
        annotation JSONB NOT NULL
    );
''')
# Commit the changes
conn.commit()
# API endpoint to get all annotations for an image
@app.route('/annotations', methods=['GET'])
def get_annotations():
    cur.execute('SELECT * FROM annotations')
    annotations = cur.fetchall()
    return jsonify([{'id': annotation[0], 'image_name': annotation[1], 'class_name': annotation[2], 'annotation': annotation[3]} for annotation in annotations])
# API endpoint to add a new annotation
# API endpoint to update an annotation
@app.route('/annotations/<id>', methods=['PUT'])
def update_annotation(id):
    data = request.get_json()
    cur.execute('UPDATE annotations SET image_name = %s, class_name = %s, annotation = %s WHERE id = %s RETURNING *', (data['image_name'], data['class_name'], data['annotation'], id))
    annotation = cur.fetchone()
    conn.commit()
    return jsonify({'id': annotation[0], 'image_name': annotation[1], 'class_name': annotation[2], 'annotation': annotation[3]})
# API endpoint to delete an annotation
@app.route('/annotations/<id>', methods=['DELETE'])
def delete_annotation(id):
    cur.execute('DELETE FROM annotations WHERE id = %s', (id,))
    conn.commit()
    return jsonify({'message': 'Annotation deleted successfully'})
# Add
@app.route('/annotations', methods=['POST'])
def add_annotation():
    if 'image' in request.files:
        image = request.files['image']
        filename = secure_filename(image.filename)
        image_dir = os.path.join(os.getcwd(), 'images')
        if not os.path.exists(image_dir):
            os.makedirs(image_dir)
        image.save(os.path.join(image_dir, filename))
        class_name = request.form['class_name']
        annotation = request.form['annotation']
        cur.execute('INSERT INTO annotations (image_name, class_name, annotation) VALUES (%s, %s, %s) RETURNING *', (filename, class_name, json.dumps({"annotation": annotation})))
        annotation = cur.fetchone()
        conn.commit()
        return jsonify({'id': annotation[0], 'image_name': annotation[1], 'class_name': annotation[2], 'annotation': annotation[3]})
    else:
        return jsonify({'error': 'No image provided'}), 400
if __name__ == '__main__':
    app.run(debug=True, port=8050)