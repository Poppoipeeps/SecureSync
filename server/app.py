from flask import Flask, jsonify, request

app = Flask(__name__)

@app.route('/')
# just to check if its working
def justafun():
    return 'hi'

@app.route('/recieve-data', methods=['POST'])
#actual way to receiving
def handle_data():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400
        
    print(f"I received: {data}")
    return jsonify({"status": "recieved"}), 200
if __name__ == "__main__":
    app.run(debug=True)
    