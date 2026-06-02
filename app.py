from flask import Flask, render_template, request
import grammar_enginer as ge  # Tu archivo de lógica

app = Flask(__name__)

# Definición de la gramática para mostrarla estáticamente en la vista
GRAMMAR_RULES = [
    "Exp -> Exp | Term  O  Term",
    "Term -> Term & Factor  O  Factor",
    "Factor -> ~ Factor  O  ( Exp )  O  id"
]

# AQUÍ ESTÁ LA CORRECCIÓN: Cambiado 'codecs' por 'methods'
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        expression = request.form.get('expression', '')
        if not expression.strip():
            return render_template('index.html', error="Por favor, ingresa una expresión.", grammar=GRAMMAR_RULES)
        
        try:
            # 1. Ejecutar el Analizador Léxico (Tokenizer)
            tokens_list = ge.tokenize(expression)
            
            # Filtramos el token EOF para la tabla visual
            visual_tokens = [t for t in tokens_list if t[0] != 'EOF']
            
            # 2. Ejecutar el Analizador Sintáctico (Parser)
            parser = ge.CFGParser(tokens_list)
            ast_root = parser.parse()
            
            # 3. Obtener la derivación por la izquierda
            derivation_steps = ge.get_leftmost_derivation(ast_root)
            
            # 4. Generar la imagen del árbol en Base64
            graph_img = ge.generate_tree_image(ast_root)
            
            return render_template(
                'index.html',
                expression=expression,
                tokens=visual_tokens,
                derivation=derivation_steps,
                graph_image=graph_img,
                grammar=GRAMMAR_RULES
            )
            
        except Exception as e:
            return render_template('index.html', error=str(e), expression=expression, grammar=GRAMMAR_RULES)
            
    return render_template('index.html', grammar=GRAMMAR_RULES)

if __name__ == '__main__':
    app.run(debug=True, port=5000)