from datetime import datetime

class AntrianModel:
    @staticmethod
    def create_antrian(db, data):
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
        return {**antrian_data, "_id": str(result.inserted_id)}

    @staticmethod
    def get_all_antrian(db):
        antrian_collection = db.antrian
        antrian_list = list(antrian_collection.find().sort("nomor", 1))
        
        # Convert ObjectId to string
        for antrian in antrian_list:
            antrian['_id'] = str(antrian['_id'])
            antrian['waktu_daftar'] = antrian['waktu_daftar'].isoformat()
            if antrian.get('waktu_dipanggil'):
                antrian['waktu_dipanggil'] = antrian['waktu_dipanggil'].isoformat()
        
        return antrian_list

    @staticmethod
    def panggil_antrian(db, nomor):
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
            antrian['waktu_daftar'] = antrian['waktu_daftar'].isoformat()
            antrian['waktu_dipanggil'] = antrian['waktu_dipanggil'].isoformat()
            return antrian
        
        return None

    @staticmethod
    def selesai_antrian(db, nomor):
        antrian_collection = db.antrian
        antrian_collection.update_one(
            {"nomor": nomor},
            {"$set": {"status": "selesai"}}
        )
        return {"message": f"Antrian {nomor} selesai"}

    @staticmethod
    def reset_antrian(db):
        antrian_collection = db.antrian
        antrian_collection.delete_many({})
        return {"message": "Semua antrian telah direset"}