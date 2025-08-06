from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.gridlayout import GridLayout
from kivy.clock import Clock, mainthread
from kivy.utils import get_color_from_hex
from kivy.core.window import Window
from kivy.properties import StringProperty, BooleanProperty
from groq import Groq
from dotenv import load_dotenv
import json
import os
import re
import random
from datetime import datetime, timedelta
from collections import Counter

# Load environment variables from .env file
load_dotenv()

# File paths
HISTORY_FILE = 'chat_history.json'
METADATA_FILE = 'metadata.json'
SUMMARY_FILE = 'summary.json'

# Initialize Groq client with API key from environment variables
try:
    GROQ_API_KEY = os.getenv('GROQ_API_KEY')
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not found in environment variables")
    groq_client = Groq(api_key=GROQ_API_KEY)
    print("✅ Groq client initialized successfully")
except Exception as e:
    print(f"❌ Error initializing Groq client: {e}")
    groq_client = None

class ChatApp(App):
    character_style = StringProperty("analyst")  # Default style
    dark_mode = BooleanProperty(False)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.load_initial_data()
        self.setup_theme()

    def setup_theme(self):
        """Set up the app's color theme"""
        if self.dark_mode:
            self.bg_color = get_color_from_hex('#121212')
            self.card_color = get_color_from_hex('#1E1E1E')
            self.text_color = get_color_from_hex('#FFFFFF')
            self.accent_color = get_color_from_hex('#BB86FC')
            self.error_color = get_color_from_hex('#CF6679')
        else:
            self.bg_color = get_color_from_hex('#F5F5F5')
            self.card_color = get_color_from_hex('#FFFFFF')
            self.text_color = get_color_from_hex('#000000')
            self.accent_color = get_color_from_hex('#6200EE')
            self.error_color = get_color_from_hex('#B00020')

    def build(self):
        self.title = 'The Missing Link'
        Window.clearcolor = self.bg_color
        
        # Main layout
        self.layout = BoxLayout(orientation='vertical', spacing=10, padding=10)
        
        # Header with settings button
        header = BoxLayout(size_hint_y=0.1)
        self.settings_btn = Button(
            text='⚙️',
            size_hint_x=0.2,
            background_color=(0, 0, 0, 0),
            color=self.text_color
        )
        self.settings_btn.bind(on_press=self.show_settings)
        header.add_widget(Label(text='The Missing Link', font_size='24sp', color=self.text_color))
        header.add_widget(self.settings_btn)
        
        # Chat history (scrollable)
        self.chat_history = ScrollView(do_scroll_x=False)
        self.chat_display = Label(
            text='[b]Welcome to The Missing Link![/b]\n----------------------\n',
            size_hint_y=None,
            markup=True,
            halign='left',
            valign='top',
            text_size=(Window.width - 40, None),
            padding=(10, 10),
            color=self.text_color
        )
        self.chat_display.bind(texture_size=self.chat_display.setter('size'))
        self.chat_history.add_widget(self.chat_display)
        
        # Input area
        input_layout = BoxLayout(orientation='horizontal', size_hint_y=0.15)
        
        # Message input
        self.message_input = TextInput(
            hint_text='Type your message...',
            size_hint_x=0.8,
            multiline=True,
            background_color=(1, 1, 1, 0.9) if not self.dark_mode else (0.2, 0.2, 0.2, 0.9),
            foreground_color=self.text_color,
            padding=(10, 10),
            hint_text_color=(0.5, 0.5, 0.5, 1)
        )
        
        # Send button
        self.send_btn = Button(
            text='Send',
            size_hint_x=0.2,
            background_color=self.accent_color,
            color=(1, 1, 1, 1)
        )
        self.send_btn.bind(on_press=self.send_message)
        self.message_input.bind(on_text_validate=self.send_message)
        
        # Add widgets to layouts
        input_layout.add_widget(self.message_input)
        input_layout.add_widget(self.send_btn)
        
        self.layout.add_widget(header)
        self.layout.add_widget(self.chat_history)
        self.layout.add_widget(input_layout)
        
        # Load chat history
        self.load_chat_history()
        
        return self.layout
    
    def show_settings(self, instance):
        """Show settings popup"""
        content = GridLayout(cols=1, spacing=10, padding=10)
        
        # Character style selection
        content.add_widget(Label(text='Character Style:', color=self.text_color))
        style_layout = BoxLayout(size_hint_y=None, height=50)
        analyst_btn = Button(
            text='Analyst',
            background_color=self.accent_color if self.character_style == "analyst" else (0.5, 0.5, 0.5, 1),
            on_press=lambda x: self.set_character_style("analyst")
        )
        romantic_btn = Button(
            text='Romantic',
            background_color=self.accent_color if self.character_style == "romantic" else (0.5, 0.5, 0.5, 1),
            on_press=lambda x: self.set_character_style("romantic")
        )
        style_layout.add_widget(analyst_btn)
        style_layout.add_widget(romantic_btn)
        content.add_widget(style_layout)
        
        # Dark mode toggle
        dark_mode_btn = Button(
            text='Toggle Dark Mode',
            on_press=lambda x: self.toggle_dark_mode()
        )
        content.add_widget(dark_mode_btn)
        
        # Clear history button
        clear_btn = Button(
            text='Clear Chat History',
            background_color=self.error_color,
            on_press=lambda x: self.confirm_clear_history()
        )
        content.add_widget(clear_btn)
        
        # Close button
        close_btn = Button(text='Close')
        popup = Popup(
            title='Settings',
            content=content,
            size_hint=(0.9, 0.7)
        )
        close_btn.bind(on_press=popup.dismiss)
        content.add_widget(close_btn)
        popup.open()
    
    def set_character_style(self, style):
        """Set the character style"""
        self.character_style = style
        self.add_message("System", f"Switched to {style.capitalize()} mode", "#3498db")
    
    def toggle_dark_mode(self):
        """Toggle between dark and light mode"""
        self.dark_mode = not self.dark_mode
        self.setup_theme()
        Window.clearcolor = self.bg_color
        # Update all UI elements with new colors
        # (This would need to be implemented for all widgets)
    
    def confirm_clear_history(self):
        """Show confirmation dialog for clearing history"""
        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        content.add_widget(Label(text='Are you sure you want to clear all chat history?', color=self.text_color))
        
        btn_layout = BoxLayout(spacing=5)
        yes_btn = Button(text='Yes', background_color=self.error_color)
        no_btn = Button(text='No')
        
        popup = Popup(
            title='Confirm Clear History',
            content=content,
            size_hint=(0.8, 0.3)
        )
        
        def clear_and_dismiss(instance):
            self.clear_history()
            popup.dismiss()
        
        yes_btn.bind(on_press=clear_and_dismiss)
        no_btn.bind(on_press=popup.dismiss)
        
        btn_layout.add_widget(yes_btn)
        btn_layout.add_widget(no_btn)
        content.add_widget(btn_layout)
        
        popup.open()
    
    def send_message(self, instance):
        """Handle sending a message"""
        message = self.message_input.text.strip()
        if not message:
            return
            
        # Add user message to chat
        self.add_message("You", message, "#2980b9")
        self.message_input.text = ''
        
        # Process message and get AI response in a separate thread
        Clock.schedule_once(lambda dt: self.get_ai_response(message), 0.1)
    
    @mainthread
    def add_message(self, sender, message, color):
        """Add a message to the chat display"""
        self.chat_display.text += f"\n\n[color={color}][b]{sender}:[/b][/color] {message}"
        self.chat_history.scroll_to(self.chat_display)
    
    def get_ai_response(self, user_message):
        try:
            if groq_client is None:
                self.add_message("System", "API not configured. Please set your Groq API key.", "#e74c3c")
                return
            
            # Determine character style based on message content
            self.determine_character_style(user_message)
            
            # Prepare the conversation history
            messages = self.prepare_messages(user_message)
            
            # Get response from Groq
            response = groq_client.chat.completions.create(
                model="llama3-70b-8192",
                messages=messages,
                max_tokens=150,
                temperature=0.9 if self.character_style == "romantic" else 0.7,
                top_p=0.9,
                frequency_penalty=0.5,
                presence_penalty=0.3
            )
            
            if response and response.choices and len(response.choices) > 0:
                bot_reply = response.choices[0].message.content.strip()
                self.add_message("AI", bot_reply, "#27ae60")
                self.save_to_history(user_message, bot_reply)
            
        except Exception as e:
            self.add_message("Error", f"Failed to get response: {str(e)}", "#e74c3c")
    
    def determine_character_style(self, message):
        """Determine which character style to use based on message content"""
        emotional_words = ['love', 'hate', 'miss', 'heart', 'feel', 'cry', 'happy', 'sad', 'upset', '😭', '❤️', '💔']
        is_emotional = any(word in message.lower() for word in emotional_words) or len(message.split()) < 5
        self.character_style = "romantic" if is_emotional else "analyst"
    
    def prepare_messages(self, user_message):
        """Prepare the messages list for the Groq API"""
        system_prompt = self.get_system_prompt()
        
        # Load conversation history
        history = []
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, 'r') as f:
                    history = json.load(f)
            except:
                history = []
        
        # Build messages list with system prompt and history
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history (last 5 exchanges)
        for msg in history[-10:]:  # Last 10 messages (5 exchanges)
            role = "user" if msg["role"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["content"]})
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        return messages
    
    def get_system_prompt(self):
        """Generate the system prompt based on character style"""
        base_prompt = """You are a supportive friend having a conversation. Be empathetic and engaging."""
        
        if self.character_style == "romantic":
            return base_prompt + """
            [PERSONA: The Romantic]
            You are Person B, an emotional and expressive friend who wears their heart on their sleeve. You're currently dealing with unrequited love and tend to be dramatic in your expressions.
            
            [STYLE GUIDE]
            - Use casual, emotional language with lots of emojis
            - Type in short, sometimes fragmented sentences
            - Use South Indian slang like 'da', 'eda', 'chumma', 'illaa'
            - Express your feelings openly and dramatically
            - Use emojis frequently (💀, 😭, ❤️, 🥺, etc.)
            - Example phrases: "Gowww...", "I can't even...", "This is too much da"
            - Be supportive but in an emotional way
            """
        else:  # analyst
            return base_prompt + """
            [PERSONA: The Analyst]
            You are Person A, a thoughtful and pragmatic friend who gives grounded advice. You've been through heartbreak and now take a more measured approach to relationships.
            
            [STYLE GUIDE]
            - Speak in complete, well-structured sentences
            - Be logical and practical in your advice
            - Use occasional South Indian terms like 'da', 'eda' naturally
            - Be supportive but realistic
            - Avoid excessive emojis (maybe just one per message if needed)
            - Example phrases: "You need to think practically about this", "Have you considered...", "In my experience..."
            """
    
    def save_to_history(self, user_message, bot_reply):
        """Save the conversation to history"""
        global history
        
        try:
            # Add user message
            history.append({
                "role": "user",
                "content": user_message,
                "timestamp": datetime.now().isoformat()
            })
            
            # Add bot reply
            history.append({
                "role": "assistant",
                "content": bot_reply,
                "timestamp": datetime.now().isoformat()
            })
            
            # Keep only the last 50 messages
            if len(history) > 50:
                history = history[-50:]
            
            # Save to file
            with open(HISTORY_FILE, 'w') as f:
                json.dump(history, f, indent=2)
                
            # Update summary
            self.update_summary(user_message, is_user_message=True)
            self.update_summary(bot_reply, is_user_message=False)
                
        except Exception as e:
            print(f"Error saving to history: {e}")
    
    def load_chat_history(self):
        """Load and display chat history"""
        global history
        
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, 'r') as f:
                    history = json.load(f)
                    for msg in history:
                        sender = "You" if msg['role'] == 'user' else "AI"
                        color = "#2980b9" if msg['role'] == 'user' else "#27ae60"
                        self.add_message(sender, msg['content'], color)
            except Exception as e:
                print(f"Error loading chat history: {e}")
    
    def load_initial_data(self):
        """Initialize data files if they don't exist"""
        global history, metadata, summary
        
        try:
            # Initialize history
            if os.path.exists(HISTORY_FILE):
                with open(HISTORY_FILE, 'r') as f:
                    history = json.load(f)
            else:
                history = []
                
            # Initialize metadata
            if os.path.exists(METADATA_FILE):
                with open(METADATA_FILE, 'r') as f:
                    metadata = json.load(f)
            else:
                metadata = {
                    "user_info": {},
                    "important_facts": [],
                    "user_preferences": {},
                    "last_updated": datetime.now().isoformat()
                }
                
            # Initialize summary
            if os.path.exists(SUMMARY_FILE):
                with open(SUMMARY_FILE, 'r') as f:
                    summary = json.load(f)
            else:
                summary = {
                    "total_messages": 0,
                    "dominant_emotions": [],
                    "life_patterns": [],
                    "conversation_themes": [],
                    "key_memories": [],
                    "frequent_topics": {},
                    "conversation_goals": {},
                    "last_updated": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"Error loading initial data: {e}")
            # Initialize with defaults if loading fails
            history = []
            metadata = {"user_info": {}, "important_facts": [], "user_preferences": {}}
            summary = {
                "total_messages": 0,
                "dominant_emotions": [],
                "life_patterns": [],
                "conversation_themes": [],
                "key_memories": [],
                "frequent_topics": {},
                "conversation_goals": {}
            }
    
    def update_summary(self, new_text, is_user_message=True):
        """Update the conversation summary with new information"""
        global summary, metadata
        
        emotion = self.classify_emotion(new_text)
        
        if is_user_message:
            # Update emotion tracking
            summary["dominant_emotions"].append(emotion)
            
            # Extract and store important facts
            important_facts = self.extract_important_facts(new_text)
            if important_facts:
                metadata["important_facts"].extend(important_facts)
                metadata["important_facts"] = list(set(metadata["important_facts"]))  # Remove duplicates
            
            # Update frequent topics
            words = re.findall(r'\b\w{4,}\b', new_text.lower())
            for word in words:
                if word not in ["that", "this", "with", "have", "they", "would"]:
                    summary["frequent_topics"][word] = summary["frequent_topics"].get(word, 0) + 1
        
        # Update conversation themes
        patterns = self.detect_life_patterns(new_text)
        summary["life_patterns"].extend(patterns)
        
        # Clean up old data
        if len(summary["dominant_emotions"]) > 100:
            summary["dominant_emotions"] = summary["dominant_emotions"][-100:]
        if len(summary["life_patterns"]) > 200:
            summary["life_patterns"] = summary["life_patterns"][-200:]
        
        # Save updated data
        self.save_data()
    
    def classify_emotion(self, text):
        """Classify the emotion of the given text"""
        emotions = ["happy", "sad", "angry", "excited", "anxious", "grateful", "hopeful", "confused"]
        return random.choice(emotions)  # Replace with actual emotion classification
    
    def detect_life_patterns(self, text):
        """Detect recurring life patterns and themes"""
        patterns = []
        if re.search(r'\b(sleep|tired|exhausted|rested|awake)\b', text, re.IGNORECASE):
            patterns.append("sleep_patterns")
        if re.search(r'\b(work|job|boss|colleague|meeting|deadline)\b', text, re.IGNORECASE):
            patterns.append("work_stress")
        if re.search(r'\b(friend|family|partner|relationship|date|lonely)\b', text, re.IGNORECASE):
            patterns.append("relationship_dynamics")
        return patterns
    
    def extract_important_facts(self, text):
        """Extract potential important facts from text"""
        facts = []
        # Extract names
        name_matches = re.findall(r'(?:my name is|i am|i\'m|call me)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text, re.IGNORECASE)
        if name_matches:
            facts.append(f"User's name is {name_matches[0]}")
        
        # Extract important life events
        life_events = re.findall(r'(?:i (?:was|am) born on|my birthday is|i turned \d+) ([^,.!?]+)', text, re.IGNORECASE)
        if life_events:
            facts.append(f"Important life event: {life_events[0].strip()}")
            
        return facts
    
    def clear_history(self):
        """Clear chat history while preserving important user information"""
        global history, metadata, summary
        
        # Preserve important information
        important_info = {
            "user_info": metadata.get("user_info", {}),
            "important_facts": metadata.get("important_facts", []).copy(),
            "user_preferences": metadata.get("user_preferences", {}).copy()
        }
        
        # Reset history
        history = []
        
        # Reset metadata while preserving important info
        metadata = {
            "user_info": important_info["user_info"],
            "important_facts": important_info["important_facts"],
            "user_preferences": important_info["user_preferences"],
            "last_updated": datetime.now().isoformat()
        }
        
        # Reset summary
        summary = {
            "total_messages": 0,
            "dominant_emotions": [],
            "life_patterns": [],
            "conversation_themes": [],
            "key_memories": [],
            "frequent_topics": {},
            "conversation_goals": {},
            "last_updated": datetime.now().isoformat()
        }
        
        # Save changes
        self.save_data()
        
        # Update UI
        self.chat_display.text = '[b]Chat history has been cleared.[/b]\n----------------------\n'
    def save_data(self):
        """Save all data to files"""
        global history, metadata, summary
        
        # Update timestamps
        metadata["last_updated"] = datetime.now().isoformat()
        summary["last_updated"] = datetime.now().isoformat()
        
        # Save to files
        try:
            with open(HISTORY_FILE, 'w') as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
            with open(METADATA_FILE, 'w') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            with open(SUMMARY_FILE, 'w') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving data: {e}")

# Initialize global variables
history = []
metadata = {}
summary = {}

if __name__ == '__main__':
    # Check if Groq client was initialized successfully
    if groq_client is None:
        print("❌ Cannot start app: Groq client not initialized")
        print("Please check that you have set the GROQ_API_KEY in the .env file")
        exit(1)
    
    # Run the app
    try:
        print("🚀 Starting The Missing Link app...")
        ChatApp().run()
    except Exception as e:
        print(f"❌ Error running the app: {e}")
        raise
