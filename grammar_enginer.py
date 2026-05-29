import re
import matplotlib
matplotlib.use('Agg')  # Evita errores de hilos en servidores web
import matplotlib.pyplot as plt
import networkx as nx
import io
import base64

# =====================================================================
# 1. ANALIZADOR LÉXICO (TOKENIZER)
# =====================================================================
TOKEN_SPEC = [
    ('ID',       r'[a-zA-Z_][a-zA-Z0-9_]*'), # Variables (A, B, id, etc.)
    ('OR',       r'\|'),                     # Operador OR (Menor precedencia)
    ('AND',      r'&'),                      # Operador AND (Mediana precedencia)
    ('NOT',      r'~'),                      # Operador NOT (Máxima precedencia)
    ('LPAREN',   r'\('),                     # Paréntesis izquierdo
    ('RPAREN',   r'\)'),                     # Paréntesis derecho
    ('SKIP',     r'[ \t\n]+'),               # Ignorar espacios en blanco
    ('MISMATCH', r'.'),                      # Error léxico
]

def tokenize(code):
    tokens = []
    for mo in re.finditer('|'.join(f'(?P<{n}>{p})' for n, p in TOKEN_SPEC), code):
        kind = mo.lastgroup
        if kind == 'SKIP': continue
        elif kind == 'MISMATCH': raise SyntaxError(f'Carácter inesperado: {mo.group()}')
        else: tokens.append((kind, mo.group()))
    tokens.append(('EOF', '$'))
    return tokens

# =====================================================================
# 2. ESTRUCTURA DEL NODO DEL ÁRBOL
# =====================================================================
class Node:
    def __init__(self, name, children=None):
        self.name = name  
        self.children = children if children is not None else []

# =====================================================================
# 3. ANALIZADOR SINTÁCTICO METODOLÓGICO (ESTRICTO REGLAS GUÍA)
# =====================================================================
class CFGParser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current_token(self):
        return self.tokens[self.pos]

    def consume(self, expected_kind):
        kind, val = self.current_token()
        if kind == expected_kind:
            self.pos += 1
            return Node(val)
        raise SyntaxError(f"Se esperaba {expected_kind} pero se encontró {kind}")

    def parse(self):
        ast = self.parse_exp()
        if self.current_token()[0] != 'EOF':
            raise SyntaxError("Error: Tokens adicionales al final de la expresión.")
        return ast

    # =====================================================================
    # >>> REGLA 1 (NIVEL 1 - OR): 
    # =====================================================================
    def parse_exp(self):
        # Escanea si existe un operador OR fuera de paréntesis en el contexto actual
        scan_pos = self.pos
        paren_level = 0
        has_or = False
        
        while scan_pos < len(self.tokens):
            t_kind, _ = self.tokens[scan_pos]
            if t_kind == 'LPAREN': paren_level += 1
            elif t_kind == 'RPAREN': paren_level -= 1
            elif t_kind == 'OR' and paren_level == 0:
                has_or = True
                break
            elif t_kind == 'EOF': break
            scan_pos += 1

        if has_or:
            # ---> SELECCIÓN DE RUTA: Exp -> Exp | Term (3 hijos) 
            left_term = self.parse_term()
            if self.current_token()[0] == 'OR':
                or_node = self.consume('OR')
                left_exp_wrapped = Node('Exp', [left_term])
                right_term = self.parse_term()
                return Node('Exp', [left_exp_wrapped, or_node, right_term])
            return Node('Exp', [left_term])
        else:
            # ---> SELECCIÓN DE RUTA: Exp -> Term (1 hijo) 
            return Node('Exp', [self.parse_term()])

    # =====================================================================
    # >>> REGLA 2 (NIVEL 2 - AND): Term -> Term & Factor  O  Factor
    # =====================================================================
    def parse_term(self):
        # Escanea si existe un operador AND fuera de paréntesis en este nivel
        scan_pos = self.pos
        paren_level = 0
        has_and = False
        
        while scan_pos < len(self.tokens):
            t_kind, _ = self.tokens[scan_pos]
            if t_kind == 'LPAREN': paren_level += 1
            elif t_kind == 'RPAREN': paren_level -= 1
            elif t_kind == 'AND' and paren_level == 0:
                has_and = True
                break
            elif t_kind == 'OR' and paren_level == 0:
                break 
            elif t_kind == 'EOF': break
            scan_pos += 1

        if has_and:
            # ---> SELECCIÓN DE RUTA: Term -> Term & Factor (3 hijos) 
            left_factor = self.parse_factor()
            if self.current_token()[0] == 'AND':
                and_node = self.consume('AND')
                left_term_wrapped = Node('Term', [left_factor])
                right_factor = self.parse_factor()
                return Node('Term', [left_term_wrapped, and_node, right_factor])
            return Node('Term', [left_factor])
        else:
            # ---> SELECCIÓN DE RUTA: Term -> Factor (1 hijo) 
            return Node('Term', [self.parse_factor()])

    # =====================================================================
    # >>> REGLA 3 (NIVEL 3 - NOT/BASE): Factor -> ~ Factor | ( Exp ) | id
    # =====================================================================
    def parse_factor(self):
        kind, val = self.current_token()
        
        # ---> OPCIÓN 1: Factor -> 
        if kind == 'NOT':
            not_node = self.consume('NOT')
            factor_node = self.parse_factor()
            return Node('Factor', [not_node, factor_node])
            
        # ---> OPCIÓN 2: Factor -> 
        elif kind == 'LPAREN':
            lparen = self.consume('LPAREN')
            exp_node = self.parse_exp()
            rparen = self.consume('RPAREN')
            return Node('Factor', [lparen, exp_node, rparen])
            
        # ---> OPCIÓN 3: Factor -> 
        elif kind == 'ID':
            id_node = self.consume('ID')
            return Node('Factor', [id_node])
            
        else:
            raise SyntaxError(f"Error sintáctico en Factor cerca de: '{val}'")
# =====================================================================
# 4. GENERACIÓN DE DERIVACIÓN POR LA IZQUIERDA
# =====================================================================
def get_leftmost_derivation(root):
    steps = []
    
    def get_current_string(nodes_list):
        return " ".join([n if isinstance(n, str) else n.name for n in nodes_list])

    current_sentential = [root]
    steps.append(get_current_string(current_sentential))

    while any(isinstance(n, Node) for n in current_sentential):
        for i, item in enumerate(current_sentential):
            if isinstance(item, Node):
                replacement = item.children if item.children else [item.name]
                processed_replacement = []
                for child in replacement:
                    if not child.children and child.name in ['|', '&', '~', '(', ')'] or (item.name == 'Factor' and child.name not in ['Exp', 'Term', 'Factor']):
                        processed_replacement.append(child.name)
                    else:
                        processed_replacement.append(child)

                current_sentential = current_sentential[:i] + processed_replacement + current_sentential[i+1:]
                steps.append(get_current_string(current_sentential))
                break 
                
    return steps

# =====================================================================
# 5. ALGORITMO DE POSICIONAMIENTO GEOMÉTRICO (EVITA EL AMONTONAMIENTO)
# =====================================================================
def build_networkx_graph(node, G, node_id=0):
    current_id = node_id
    G.add_node(current_id, label=node.name)
    next_id = node_id + 1
    for child in node.children:
        G.add_edge(current_id, next_id)
        G, next_id = build_networkx_graph(child, G, next_id)
    return G, next_id

def generate_tree_image(root):
    G = nx.DiGraph()
    G, _ = build_networkx_graph(root, G)
    
    pos = {}
    
    # Este diccionario guardará dinámicamente el tamaño acumulado de los subárboles 
    # para empujar y separar los nodos hermanos proporcionalmente a su densidad de hijos
    def calculate_sub_widths(node_idx):
        successors = list(G.successors(node_idx))
        if not successors:
            return 1
        return sum(calculate_sub_widths(child) for child in successors)

    # Función de asignación de coordenadas cartesianas X, Y limpia
    def assign_coordinates(node_idx, x_center, depth, total_width_allowed):
        pos[node_idx] = (x_center, -depth * 1.5) # Aumentamos la distancia vertical multiplicando por 1.5
        successors = list(G.successors(node_idx))
        if not successors:
            return
        
        # Obtenemos los pesos horizontales que necesita cada hijo para no colisionar
        child_widths = [calculate_sub_widths(c) for c in successors]
        total_child_width = sum(child_widths)
        
        # Empezamos el trazado desde el extremo izquierdo asignado a este subárbol
        current_x = x_center - (total_width_allowed / 2)
        
        for i, child_idx in enumerate(successors):
            # Porcentaje del espacio total asignado a este hijo específico
            fraction = child_widths[i] / total_child_width
            allocated_space = fraction * total_width_allowed
            
            # Centramos al hijo dentro de su porción de terreno asignada
            child_x_center = current_x + (allocated_space / 2)
            
            # Llamada recursiva hacia el siguiente nivel del árbol
            assign_coordinates(child_idx, child_x_center, depth + 1, allocated_space * 0.95)
            current_x += allocated_space

    if len(G.nodes) > 0:
        # Iniciamos en la coordenada X=0, Nivel Y=0, con un ancho elástico de 20 unidades de dispersión
        assign_coordinates(0, 0.0, 0, 20.0)

    labels = nx.get_node_attributes(G, 'label')
    
    # Mapeo cromático profesional para la defensa del laboratorio
    node_colors = []
    for node_idx in G.nodes:
        lbl = labels[node_idx]
        if lbl in ['Exp', 'Term', 'Factor']:
            node_colors.append("#2980b9") # Azul formal para No Terminales
        else:
            node_colors.append("#e67e22") # Naranja descriptivo para Terminales u Operadores

    # Ajustamos el lienzo de matplotlib para que sea espacioso
    plt.figure(figsize=(11, 8))
    
    # Dibujamos las aristas con curvas o líneas limpias y estilizadas
    nx.draw_networkx_edges(G, pos, edge_color="#bdc3c7", width=1.5, arrows=False)
    
    # Dibujamos los círculos de los nodos con un tamaño uniforme ideal (node_size=1600)
    nx.draw_networkx_nodes(G, pos, node_size=1600, node_color=node_colors, edgecolors="#2c3e50", linewidths=1)
    
    # Insertamos las etiquetas centradas perfectamente y legibles
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=10, font_weight="bold", font_color="white")
    
    # Limpieza de márgenes decorativos innecesarios
    plt.axis('off')
    
    # Exportamos a Base64 con alta densidad de pixeles (dpi=160)
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=160)
    buf.seek(0)
    image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close()
    return image_base64