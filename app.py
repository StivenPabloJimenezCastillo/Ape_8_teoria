from flask import Flask, render_template, request, jsonify
from grammar_enginer import tokenize, CFGParser, get_leftmost_derivation, generate_tree_image

app = Flask(__name__)

# Casos de prueba adicionales sugeridos por fuera de los del documento
PRUEBAS_SUGERIDAS = [
    "X & Y & Z",
    "~(P | Q)",
    "Alfa & ~Beta | Gamma",
    "(A | B) & ~(C | D)"
]

@app.route('/', methods=['GET', 'POST'])
def index():
    resultado = None
    error = None
    expresion_evaluada = ""
    
    if request.method == 'POST':
        expresion_evaluada = request.form.get('expresion', '')
        try:
            tokens = tokenize(expresion_evaluada)
            parser = CFGParser(tokens)
            ast_root = parser.parse()
            
            # Generar datos requeridos por la práctica
            derivacion = get_leftmost_derivation(ast_root)
            imagen_arbol = generate_tree_image(ast_root)
            
            resultado = {
                "derivacion": derivacion,
                "imagen": imagen_arbol
            }
        except Exception as e:
            error = str(e)

    return render_template('index.html', 
                           pruebas=PRUEBAS_SUGERIDAS, 
                           resultado=resultado, 
                           error=error, 
                           expresion=expresion_evaluada)

if __name__ == '__main__':
    # Ejecutar servidor local en puerto 5000
    app.run(debug=True)