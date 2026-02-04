from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from datetime import datetime
import os
import logging

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# MongoDB Connection dengan error handling lebih baik
def get_mongo_client():
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://admin:password123@mongodb:27017/')
    logger.info(f'Connecting to MongoDB at: {mongo_uri}')
    
    # Atur timeout yang lebih lama
    client = MongoClient(
        mongo_uri,
        serverSelectionTimeoutMS=10000,
        connectTimeoutMS=10000,
        socketTimeoutMS=10000,
        retryWrites=True,
        retryReads=True
    )
    
    # Test koneksi
    try:
        client.admin.command('ping')
        logger.info('MongoDB connection successful!')
    except Exception as e:
        logger.error(f'MongoDB connection failed: {e}')
        raise
    
    return client

# Inisialisasi client
try:
    client = get_mongo_client()
    db = client['antrian_db']
    logger.info(f'Using database: {db.name}')
except Exception as e:
    logger.error(f'Failed to initialize MongoDB: {e}')
    client = None
    db = None

# Model Antrian
class AntrianModel:
    @staticmethod
    def create_antrian(db, data):
        if not db:
            raise Exception("Database not connected")
            
        antrian_collection = db.antrian
        
        # Get last antrian number
        last_antrian = antrian_collection.find_one(
            {}, 
            sort=[("nomor", -1)]
        )
        
        nomor_antrian = 1
        if last_antrian:
            nomor_antrian = last_antrian['nomor'] + 1
        
        antrian_data = {
            "nomor": nomor_antrian,
            "nama": data.get('nama', 'Pelanggan'),
            "layanan": data.get('layanan', 'Umum'),
            "status": "menunggu",
            "waktu_daftar": datetime.now(),
            "waktu_dipanggil": None
        }
        
        result = antrian_collection.insert_one(antrian_data)
        antrian_data['_id'] = str(result.inserted_id)
        
        # Convert datetime to string untuk response
        antrian_data['waktu_daftar'] = antrian_data['waktu_daftar'].isoformat()
        if antrian_data.get('waktu_dipanggil'):
            antrian_data['waktu_dipanggil'] = antrian_data['waktu_dipanggil'].isoformat()
        
        return antrian_data

    @staticmethod
    def get_all_antrian(db):
        if not db:
            raise Exception("Database not connected")
            
        antrian_collection = db.antrian
        antrian_list = list(antrian_collection.find().sort("nomor", 1))
        
        # Convert ObjectId to string dan datetime to ISO format
        for antrian in antrian_list:
            antrian['_id'] = str(antrian['_id'])
            if isinstance(antrian['waktu_daftar'], datetime):
                antrian['waktu_daftar'] = antrian['waktu_daftar'].isoformat()
            if antrian.get('waktu_dipanggil') and isinstance(antrian['waktu_dipanggil'], datetime):
                antrian['waktu_dipanggil'] = antrian['waktu_dipanggil'].isoformat()
        
        return antrian_list

    @staticmethod
    def panggil_antrian(db, nomor):
        if not db:
            raise Exception("Database not connected")
            
        antrian_collection = db.antrian
        antrian = antrian_collection.find_one({"nomor": nomor})
        
        if antrian:
            update_data = {
                "status": "sedang_dilayani",
                "waktu_dipanggil": datetime.now()
            }
            antrian_collection.update_one(
                {"nomor": nomor},
                {"$set": update_data}
            )
            antrian.update(update_data)
            antrian['_id'] = str(antrian['_id'])
            
            # Convert datetime
            if isinstance(antrian['waktu_daftar'], datetime):
                antrian['waktu_daftar'] = antrian['waktu_daftar'].isoformat()
            if isinstance(antrian['waktu_dipanggil'], datetime):
                antrian['waktu_dipanggil'] = antrian['waktu_dipanggil'].isoformat()
                
            return antrian
        
        return None

    @staticmethod
    def selesai_antrian(db, nomor):
        if not db:
            raise Exception("Database not connected")
            
        antrian_collection = db.antrian
        result = antrian_collection.update_one(
            {"nomor": nomor},
            {"$set": {"status": "selesai"}}
        )
        
        if result.modified_count > 0:
            return {"message": f"Antrian {nomor} selesai"}
        return {"message": f"Antrian {nomor} tidak ditemukan"}

    @staticmethod
    def reset_antrian(db):
        if not db:
            raise Exception("Database not connected")
            
        antrian_collection = db.antrian
        result = antrian_collection.delete_many({})
        return {"message": f"Semua antrian ({result.deleted_count}) telah direset"}

@app.route('/')
def home():
    return jsonify({
        "message": "API Antrian Berjalan",
        "status": "connected" if db else "disconnected",
        "endpoints": {
            "ambil_antrian": "POST /api/antrian",
            "daftar_antrian": "GET /api/antrian",
            "panggil_antrian": "PUT /api/antrian/panggil/<int:nomor>",
            "selesai_antrian": "PUT /api/antrian/selesai/<int:nomor>",
            "reset_antrian": "DELETE /api/antrian/reset"
        }
    })

@app.route('/health')
def health_check():
    try:
        if client:
            client.admin.command('ping')
            return jsonify({
                "status": "healthy",
                "database": "connected",
                "timestamp": datetime.now().isoformat()
            })
        return jsonify({
            "status": "unhealthy",
            "database": "disconnected",
            "timestamp": datetime.now().isoformat()
        }), 503
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "database": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 503

@app.route('/api/antrian', methods=['POST'])
def ambil_antrian():
    try:
        if not db:
            return jsonify({
                "success": False,
                "message": "Database not connected"
            }), 503
            
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "message": "No data provided"
            }), 400
            
        antrian = AntrianModel.create_antrian(db, data)
        return jsonify({
            "success": True,
            "message": "Antrian berhasil diambil",
            "data": antrian
        }), 201
    except Exception as e:
        logger.error(f"Error in ambil_antrian: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

@app.route('/api/antrian', methods=['GET'])
def daftar_antrian():
    try:
        if not db:
            return jsonify({
                "success": False,
                "message": "Database not connected"
            }), 503
            
        antrian_list = AntrianModel.get_all_antrian(db)
        return jsonify({
            "success": True,
            "data": antrian_list,
            "count": len(antrian_list)
        })
    except Exception as e:
        logger.error(f"Error in daftar_antrian: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

@app.route('/api/antrian/panggil/<int:nomor>', methods=['PUT'])
def panggil_antrian(nomor):
    try:
        if not db:
            return jsonify({
                "success": False,
                "message": "Database not connected"
            }), 503
            
        antrian = AntrianModel.panggil_antrian(db, nomor)
        if antrian:
            return jsonify({
                "success": True,
                "message": f"Antrian {nomor} dipanggil",
                "data": antrian
            })
        return jsonify({
            "success": False,
            "message": f"Antrian {nomor} tidak ditemukan"
        }), 404
    except Exception as e:
        logger.error(f"Error in panggil_antrian: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

@app.route('/api/antrian/selesai/<int:nomor>', methods=['PUT'])
def selesai_antrian(nomor):
    try:
        if not db:
            return jsonify({
                "success": False,
                "message": "Database not connected"
            }), 503
            
        result = AntrianModel.selesai_antrian(db, nomor)
        return jsonify({
            "success": True,
            "message": result['message']
        })
    except Exception as e:
        logger.error(f"Error in selesai_antrian: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

@app.route('/api/antrian/reset', methods=['DELETE'])
def reset_antrian():
    try:
        if not db:
            return jsonify({
                "success": False,
                "message": "Database not connected"
            }), 503
            
        result = AntrianModel.reset_antrian(db)
        return jsonify({
            "success": True,
            "message": result['message']
        })
    except Exception as e:
        logger.error(f"Error in reset_antrian: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

@app.errorhandler(404)
def not_found(e):
    return jsonify({
        "success": False,
        "message": "Endpoint not found"
    }), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({
        "success": False,
        "message": "Internal server error"
    }), 500

if __name__ == '__main__':
    # Bind ke semua interface
    app.run(host='0.0.0.0', port=5000, debug=True)