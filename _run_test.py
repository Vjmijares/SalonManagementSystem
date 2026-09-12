from app import create_app
app = create_app()
app.run(debug=False, use_reloader=False, port=5000, host="127.0.0.1")
