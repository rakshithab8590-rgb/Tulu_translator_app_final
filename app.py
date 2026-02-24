from flask import Flask, render_template, request, jsonify, session
#import torch
try:
    import torch
except Exception:
    torch = None
import numpy as np
import nltk
from nltk.stem.porter import PorterStemmer
import json
import os
import pickle
import time
import sqlite3
from datetime import datetime
from functools import wraps
import hashlib
import re   # ✅ CHANGE 1: Added

nltk.download('punkt', quiet=True)

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'
app.config['DATABASE'] = 'tulu_connect.db'
stemmer = PorterStemmer()

def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                input_text TEXT NOT NULL,
                output_text TEXT NOT NULL,
                method TEXT NOT NULL,
                confidence TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS lookup_dictionary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                english TEXT UNIQUE NOT NULL,
                tulu TEXT NOT NULL,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()

MODEL_PATH = "./model/tulu_translation_model.pth"
LOOKUP_PATH = "./model/tulu_lookup.pkl"

def tokenize(sentence):
    return nltk.word_tokenize(sentence)

def stem(word):
    return stemmer.stem(word.lower())

def bag_of_words(tokenized_sentence, words):
    sentence_words = [stem(word) for word in tokenized_sentence]
    bag = np.zeros(len(words), dtype=np.float32)
    for idx, w in enumerate(words):
        if w in sentence_words: 
            bag[idx] = 1
    return bag

class NeuralNet(torch.nn.Module):
    def __init__(self, input_size, hidden_size, num_classes):
        super(NeuralNet, self).__init__()
        self.l1 = torch.nn.Linear(input_size, hidden_size) 
        self.l2 = torch.nn.Linear(hidden_size, hidden_size) 
        self.l3 = torch.nn.Linear(hidden_size, num_classes)
        self.relu = torch.nn.ReLU()
    
    def forward(self, x):
        out = self.l1(x)
        out = self.relu(out)
        out = self.l2(out)
        out = self.relu(out)
        out = self.l3(out)
        return out

translator = {
    'model': None,
    'all_words': None,
    'unique_tags': None,
    'lookup_dict': None,
    'model_loaded': False,
    'lookup_loaded': False
}

# ✅ CHANGE 2: Added function to ignore ? . ! etc + handle case insensitive
def clean_text(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)  # removes special characters like ? . ! ,
    text = re.sub(r"\s+", " ", text)    # removes extra spaces
    return text

def load_model():
    if os.path.exists(LOOKUP_PATH):
        try:
            with open(LOOKUP_PATH, 'rb') as f:
                translator['lookup_dict'] = pickle.load(f)
                save_lookup_to_db()
            translator['lookup_loaded'] = True
        except Exception as e:
            print(f"Failed to load lookup dictionary: {e}")
    
    if os.path.exists(MODEL_PATH):
        try:
            checkpoint = torch.load(MODEL_PATH, map_location=torch.device('cpu'))
            translator['all_words'] = checkpoint['all_words']
            translator['unique_tags'] = checkpoint['tags']
            translator['model'] = NeuralNet(
                checkpoint['input_size'],
                checkpoint['hidden_size'],
                checkpoint['output_size']
            )
            translator['model'].load_state_dict(checkpoint['model_state'])
            translator['model'].eval()
            translator['model_loaded'] = True
            return True
        except Exception as e:
            print(f"Failed to load neural model: {e}")
            return False
    else:
        print(f"Model file not found at: {MODEL_PATH}")
        return False

def save_lookup_to_db():
    if translator['lookup_dict']:
        conn = get_db()
        cursor = conn.cursor()
        for english, tulu in translator['lookup_dict'].items():
            cursor.execute('''
                INSERT OR REPLACE INTO lookup_dictionary (english, tulu) 
                VALUES (?, ?)
            ''', (clean_text(english), tulu))   # ✅ CHANGE: store cleaned english
        conn.commit()
        conn.close()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not username or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (username, email, password) 
            VALUES (?, ?, ?)
        ''', (username, email, hashed_password))
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        session['user_id'] = user_id
        session['username'] = username
        
        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'username': username
        })
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username or email already exists'}), 409

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, username FROM users 
        WHERE username = ? AND password = ?
    ''', (username, hashed_password))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'username': user['username']
        })
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out'})

@app.route('/api/translate', methods=['POST'])
@login_required
def translate():
    start_time = time.time()
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data received'}), 400
        
        text = data.get('text', '').strip()
        method = data.get('method', 'simple')
        
        if not text:
            return jsonify({'error': 'Please enter text to translate'}), 400
        
        conn = get_db()
        cursor = conn.cursor()

        # ✅ clean input before searching in DB
        cleaned_text = clean_text(text)

        cursor.execute('''
            SELECT tulu FROM lookup_dictionary 
            WHERE english = ?
        ''', (cleaned_text,))
        exact_match = cursor.fetchone()

        if method == 'simple':
            if exact_match:
                translation = exact_match['tulu']
                confidence = '100%'
            else:
                words = cleaned_text.split()
                translated_words = []
                matched_count = 0

                for word in words:
                    cursor.execute('''
                        SELECT tulu FROM lookup_dictionary 
                        WHERE english = ?
                    ''', (word,))
                    match = cursor.fetchone()

                    if match:
                        translated_words.append(match['tulu'])
                        matched_count += 1
                    else:
                        translated_words.append(f"[{word}]")

                translation = " ".join(translated_words)

                if len(words) > 0:
                    confidence = f"{(matched_count / len(words)) * 100:.0f}%"
                else:
                    confidence = "0%"

            cursor.execute('''
                INSERT INTO translations 
                (user_id, input_text, output_text, method, confidence) 
                VALUES (?, ?, ?, ?, ?)
            ''', (session['user_id'], text, translation, method, confidence))
            conn.commit()
            
            conn.close()
            return jsonify({
                'translation': translation,
                'confidence': confidence,
                'method': 'lookup'
            })

        elif method == 'model':
            if translator['model_loaded']:
                try:
                    tokens = tokenize(text.lower())
                    bag = bag_of_words(tokens, translator['all_words'])
                    bag = bag.reshape(1, -1)
                    bag_tensor = torch.from_numpy(bag).float()
                    
                    with torch.no_grad():
                        output = translator['model'](bag_tensor)
                        probabilities = torch.softmax(output, dim=1)
                        _, predicted_idx = torch.max(output, 1)
                        
                        predicted_tag = translator['unique_tags'][predicted_idx.item()]
                        confidence = probabilities[0][predicted_idx.item()].item()
                        # ✅ If confidence is low, don't give wrong translation
                    

                    
                    cursor.execute('''
                        INSERT INTO translations 
                        (user_id, input_text, output_text, method, confidence) 
                        VALUES (?, ?, ?, ?, ?)
                    ''', (session['user_id'], text, predicted_tag, method, f"{confidence:.1%}"))
                    conn.commit()
                    conn.close()
                    
                    return jsonify({
                        'translation': predicted_tag,
                        'confidence': f"{confidence:.1%}",
                        'method': 'neural_model'
                    })
                except Exception as e:
                    conn.close()
                    return jsonify({'error': f'Model error: {str(e)}'}), 500
            else:
                conn.close()
                return jsonify({'error': 'Neural model not loaded'}), 500
        
        conn.close()
        return jsonify({'error': 'Invalid method'}), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/history', methods=['GET'])
@login_required
def get_history():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT input_text, output_text, method, confidence, created_at 
        FROM translations 
        WHERE user_id = ? 
        ORDER BY created_at DESC 
        LIMIT 20
    ''', (session['user_id'],))
    history = cursor.fetchall()
    conn.close()
    
    return jsonify({'history': [
        dict(row) for row in history
    ]})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM users')
        user_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM translations')
        translation_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM lookup_dictionary')
        vocab_size = cursor.fetchone()[0]
        
        cursor.execute('''
            SELECT method, COUNT(*) as count 
            FROM translations 
            GROUP BY method
        ''')
        method_stats = cursor.fetchall()
        
        conn.close()
        
        stats = {
            'user_count': user_count,
            'translation_count': translation_count,
            'vocab_size': vocab_size,
            'method_stats': dict(method_stats) if method_stats else {},
            'model_loaded': translator['model_loaded'],
            'lookup_loaded': translator['lookup_loaded']
        }
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['GET'])
def search_translations():
    query = request.args.get('q', '')
    if not query:
        return jsonify({'suggestions': []})
    
    conn = get_db()
    cursor = conn.cursor()

    query_clean = clean_text(query)

    cursor.execute('''
        SELECT english, tulu FROM lookup_dictionary 
        WHERE english LIKE ? 
        LIMIT 10
    ''', (f'{query_clean}%',))
    results = cursor.fetchall()
    conn.close()
    
    return jsonify({
        'suggestions': [row['english'] for row in results],
        'results': [dict(row) for row in results]
    })

@app.route('/')
def serve_index():
    return render_template('index.html')

@app.route('/map')
def serve_map():
    return render_template('map.html')

@app.route('/map.html')
def serve_map_html():
    return render_template('map.html')

@app.route('/blogs')
def serve_blogs():
    return render_template('blog.html')
@app.route('/blood')
def serve_blood():
    return render_template('blood.html')

@app.route('/blog/<int:blog_id>')
def blog_detail(blog_id):

    blogs = {
        1: {
            "title": "Tulu Language Gains Momentum with New Script Workshop in Nanilitaru",
            "date": "09 Nov 2025",
            "place": "Nanilitaru",
            "content": """The Bale Tulu Script Workshop held at Nanilitaru Mulladka–Mundkuru on 9 November 2025 became a strong step towards preserving and promoting the Tulu language and its script. The workshop showed how the interest in learning Tulu is increasing among students, youth, and cultural supporters. The event was organized with the aim of spreading awareness about the importance of the Tulu script, encouraging people to not only speak the language but also learn how to read and write it. Many participants actively took part in the session and practiced writing the script.
            Speakers highlighted that workshops like this help protect the cultural identity of Tulunadu and keep the language alive for future generations. The program also motivated the community to support more such learning initiatives in different villages and towns.."""},

        2: {
            "title": "Jai Tulunad Celebrates 11th Anniversary Online",
            "date": "10 Aug 2025",
            "place": "Online",
            "content": """Jai Tulunad (R.) marked its 11th anniversary with a special online celebration, bringing together members and supporters from across Tulunadu and other regions. The virtual event reflected the organisation’s steady journey in promoting Tulu language, culture, and traditional values.

The program included speeches from senior members, cultural messages, and a brief look back at key achievements over the past eleven years. Speakers highlighted the importance of unity in protecting Tulunadu’s identity and encouraged people to take pride in their mother tongue and heritage.

The celebration also focused on youth involvement, motivating young members to actively participate in cultural programs, learn the Tulu script, and support future initiatives. The event concluded with thanks to all members and well-wishers, along with a strong commitment to continue working for Tulunadu’s cultural growth.
"""
        },
        3: {
            "title": "Marapandi Aati Celebration by Jai Tulunad (R) Kasaragod Unit: A Tribute to Tulu Culture",
            "date": "27 Jul 2025",
            "place": "Kasaragod",
            "content": """  Kasaragod Unit organized the traditional “Marapandi Aati” celebration as a tribute to the rich culture and customs of Tulunadu. The event was held with great enthusiasm, bringing together community members to relive the spirit of the Aati season and its cultural importance.

The program featured traditional rituals, folk-style celebrations, and cultural activities that highlighted the deep connection between Tulunadu’s heritage and everyday life. Elders explained the significance of Aati traditions and how they reflect discipline, unity, and respect for nature and community values.

Members of Jai Tulunad (R.) also encouraged the younger generation to learn and preserve these traditions, ensuring they continue for future generations. The celebration concluded with cultural messages and appreciation for all participants, making it a memorable and meaningful event for everyone involved.
"""
        },
        4: {
            "title": "Tulunada Mahathme Website Launched: A Digital Hub for Tulu Language & Culture",
            "date": "14 Jan 2026",
            "place": "Kasrod",
            "content": """A new digital platform called “Tulunada Mahathme” has been launched on January 14, 2026, with the aim of promoting the Tulu language, Tulu script (Tulu Lipi), and the rich heritage of the Tulunad region. The website, www.tulunadamahathme.in
, is designed to serve as a one-stop destination for people who want to learn, explore, and connect with everything related to Tulunadu.

The platform provides useful resources for learners at different levels, including Tulu Lipi learning tutorials, tools to improve spoken Tulu, and cultural information that helps users understand the depth of the region’s traditions. It also features educational and engaging content such as blogs, dictionaries, and knowledge-sharing sections, making it helpful for students, researchers, and the general public.

Developed by Rai Softech, the website focuses on preserving and spreading Tulu traditions in a modern way through digital access. Special sections highlight important cultural elements such as temples, local folklore, and unique traditions like Bhoota Kola, helping users learn more about the spiritual and cultural identity of Tulunad.

With community engagement as one of its key goals, Tulunada Mahathme also encourages people to participate, share knowledge, and contribute to the growth of the language and culture. Overall, this launch is seen as a meaningful step toward keeping Tulu language and heritage alive for future generations through technology."""
        },
        5: {
            "title": "Tulu Drama “Mayakada Mani” to be Staged by Mulund Bunts at Kurla",
            "date": "11 January 2026",
            "place": "Buntara Bhavana, Kurla",
            "content": """A cultural treat for Tulu drama lovers is on the way as the Mulund Bunts are set to present a Tulu drama titled “Mayakada Mani” on January 11, 2026. The event will be held at Buntara Bhavana, Kurla, and is expected to attract a large audience from the Tulu-speaking community and cultural supporters in Mumbai.

Tulu drama has always been an important part of Tulunadu’s identity, known for its strong storytelling, humor, emotions, and social messages. Programs like this not only entertain but also help in preserving the Tulu language and cultural traditions, especially for people living outside Tulunadu.

The upcoming show “Mayakada Mani” is anticipated to be a memorable performance, showcasing the talent and dedication of artists who work hard to keep Tulu theatre alive. Such cultural events strengthen community bonding and create opportunities for the younger generation to stay connected to their roots.

The drama presentation by Mulund Bunts is a wonderful initiative to promote Tulu art and culture, and it stands as a proud moment for everyone who supports Tulu heritage.
🏛️ Organized by: Mulund Bunts"""
        },
        6: {
            "title": "St Aloysius University to Host Tulu National Seminar “Tulu Baravu Baaseda Paripu” (2026–27)",
            "date": "2025-26",
            "place": "St Aloysius college",
            "content": """St Aloysius (Deemed to be University) is set to organize a Tulu National Seminar titled “Tulu Baravu Baaseda Paripu” as part of its 2026–27 academic activities. This seminar is an important step towards promoting the Tulu language, literature, and cultural studies through an academic platform.

The event will bring together research scholars, language experts, writers, and cultural enthusiasts to discuss the development and growth of Tulu writing traditions, language structure, and the role of Tulu in modern education and society. It is expected to create meaningful discussions on how Tulu can be preserved, strengthened, and passed on to future generations through research, documentation, and community involvement.

Through this seminar, St Aloysius University continues its commitment to supporting regional languages and encouraging students and scholars to explore the rich heritage of Tulunadu in a scholarly and creative way."""
        }
    }

    blog = blogs.get(blog_id)
    if not blog:
        return "Blog not found", 404

    return render_template("blog_detail.html", blog=blog)


if __name__ == '__main__':
    init_db()
    load_model()
    print("=" * 60)
    print("TULUCONNECT SERVER STARTING")
    print("=" * 60)
    print("Database initialized")
    print("Models loaded")
    print("\nServer Endpoints:")
    print("POST /api/register    - User registration")
    print("POST /api/login       - User login")
    print("POST /api/logout      - User logout")
    print("POST /api/translate   - Translation endpoint")
    print("GET  /api/history     - User translation history")
    print("GET  /api/stats       - System statistics")
    print("GET  /api/search      - Search suggestions")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
