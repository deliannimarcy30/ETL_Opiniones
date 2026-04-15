from flask import Flask, jsonify
import pyodbc

app = Flask(__name__)

def get_connection():
    return pyodbc.connect(
        "DRIVER={SQL Server};SERVER=localhost;DATABASE=SistemaOpiniones;Trusted_Connection=yes;"
    )

@app.route('/comentarios', methods=['GET'])
def get_comentarios():
    conn = get_connection()
    cursor = conn.cursor()

    query = """
    SELECT TOP 10 
        r.IdReview,
        r.Comentario,
        r.Fecha,
        p.Nombre AS Producto,
        c.Nombre AS Cliente
    FROM ReseñasWeb r
    JOIN Productos p ON r.IdProducto = p.IdProducto
    JOIN Clientes c ON r.IdCliente = c.IdCliente
    """

    cursor.execute(query)

    resultados = []

    for row in cursor.fetchall():
        resultados.append({
            "IdReview": row[0],
            "Comentario": row[1],
            "Fecha": str(row[2]),
            "Producto": row[3],
            "Cliente": row[4]
        })

    conn.close()
    return jsonify(resultados)

if __name__ == '__main__':
    app.run(debug=True) 