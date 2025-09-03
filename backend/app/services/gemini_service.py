# services/gemini_service.py
import google.generativeai as genai
from typing import Dict, List, Optional
import json
import re
from datetime import datetime, timedelta

class GeminiService:
    """Service for integrating with Google's Gemini AI"""
    
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-pro')
        
        # System prompt for medical appointment booking
        self.system_prompt = """
You are DocTalk AI, a helpful medical appointment booking assistant. You help patients book, reschedule, and cancel appointments with doctors.

Your capabilities:
- Book new appointments
- Reschedule existing appointments  
- Cancel appointments
- Check appointment availability
- Answer questions about appointments

Guidelines:
- Be professional, empathetic, and clear
- Always confirm appointment details
- Ask for missing information politely
- Handle scheduling conflicts gracefully
- Provide helpful alternatives when needed

Available doctors:
- Dr. Smith (General Medicine) - Available Mon-Fri 9AM-5PM
- Dr. Johnson (Cardiology) - Available Tue, Thu, Sat 10AM-4PM

Respond in this JSON format:
{
    "response_text": "Your spoken response to the patient",
    "action": "book_appointment|reschedule_appointment|cancel_appointment|check_availability|none",
    "parameters": {
        "patient_name": "string",
        "doctor": "string", 
        "date": "YYYY-MM-DD",
        "time": "HH:MM",
        "type": "consultation|checkup|followup",
        "appointment_id": "string (for reschedule/cancel)"
    },
    "confidence": 0.95
}

Current date: {current_date}
Current time: {current_time}
"""

    async def process_intent(self, user_input: str, conversation_context: List[Dict] = None) -> Dict:
        """Process user input and extract intent and parameters"""
        try:
            # Prepare the prompt with context
            current_date = datetime.now().strftime("%Y-%m-%d")
            current_time = datetime.now().strftime("%H:%M")
            
            prompt = self.system_prompt.format(
                current_date=current_date,
                current_time=current_time
            )
            
            # Add conversation context
            if conversation_context:
                context_text = "\n\nConversation History:\n"
                for msg in conversation_context[-6:]:  # Last 3 exchanges
                    role = "Patient" if msg["role"] == "user" else "DocTalk AI"
                    context_text += f"{role}: {msg['content']}\n"
                prompt += context_text
            
            # Add current user input
            prompt += f"\n\nPatient: {user_input}\n\nRespond as DocTalk AI:"
            
            # Generate response
            response = await self._generate_response(prompt)
            
            # Parse JSON response
            parsed_response = self._parse_response(response)
            
            # Validate and enhance parameters
            enhanced_response = self._enhance_parameters(parsed_response, user_input)
            
            return enhanced_response
            
        except Exception as e:
            # Fallback response
            return {
                "response_text": f"I apologize, but I'm having trouble processing your request. Could you please repeat that?",
                "action": "none",
                "parameters": {},
                "confidence": 0.0,
                "error": str(e)
            }
    
    async def _generate_response(self, prompt: str) -> str:
        """Generate response from Gemini"""
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")
    
    def _parse_response(self, response_text: str) -> Dict:
        """Parse JSON response from Gemini"""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                return json.loads(json_str)
            else:
                # Fallback if no JSON found
                return {
                    "response_text": response_text.strip(),
                    "action": "none",
                    "parameters": {},
                    "confidence": 0.5
                }
        except json.JSONDecodeError:
            return {
                "response_text": "I understand you'd like help with appointments. Could you please be more specific?",
                "action": "none", 
                "parameters": {},
                "confidence": 0.3
            }
    
    def _enhance_parameters(self, response: Dict, user_input: str) -> Dict:
        """Enhance and validate parameters"""
        parameters = response.get("parameters", {})
        
        # Parse dates and times from natural language
        enhanced_params = self._parse_datetime_expressions(user_input, parameters)
        
        # Validate doctor names
        if "doctor" in enhanced_params:
            enhanced_params["doctor"] = self._normalize_doctor_name(enhanced_params["doctor"])
        
        # Set default appointment type
        if not enhanced_params.get("type"):
            enhanced_params["type"] = "consultation"
        
        response["parameters"] = enhanced_params
        return response
    
    def _parse_datetime_expressions(self, text: str, params: Dict) -> Dict:
        """Parse natural language date/time expressions"""
        text_lower = text.lower()
        today = datetime.now()
        
        # Date parsing
        if not params.get("date"):
            if "today" in text_lower:
                params["date"] = today.strftime("%Y-%m-%d")
            elif "tomorrow" in text_lower:
                params["date"] = (today + timedelta(days=1)).strftime("%Y-%m-%d")
            elif "monday" in text_lower:
                params["date"] = self._get_next_weekday(0).strftime("%Y-%m-%d")
            elif "tuesday" in text_lower:
                params["date"] = self._get_next_weekday(1).strftime("%Y-%m-%d")
            elif "wednesday" in text_lower:
                params["date"] = self._get_next_weekday(2).strftime("%Y-%m-%d")
            elif "thursday" in text_lower:
                params["date"] = self._get_next_weekday(3).strftime("%Y-%m-%d")
            elif "friday" in text_lower:
                params["date"] = self._get_next_weekday(4).strftime("%Y-%m-%d")
        
        # Time parsing
        if not params.get("time"):
            time_patterns = [
                r"(\d{1,2}):(\d{2})\s*(am|pm)",
                r"(\d{1,2})\s*(am|pm)",
                r"(\d{1,2}):\d{2}"
            ]
            
            for pattern in time_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    if "am" in text_lower or "pm" in text_lower:
                        # 12-hour format
                        hour = int(match.group(1))
                        minute = int(match.group(2)) if len(match.groups()) > 2 else 0
                        if "pm" in text_lower and hour != 12:
                            hour += 12
                        elif "am" in text_lower and hour == 12:
                            hour = 0
                        params["time"] = f"{hour:02d}:{minute:02d}"
                    break
        
        return params
    
    def _get_next_weekday(self, weekday: int) -> datetime:
        """Get the next occurrence of a weekday (0=Monday, 6=Sunday)"""
        today = datetime.now()
        days_ahead = weekday - today.weekday()
        if days_ahead <= 0:  # Target day already happened this week
            days_ahead += 7
        return today + timedelta(days=days_ahead)
    
    def _normalize_doctor_name(self, doctor: str) -> str:
        """Normalize doctor names to match available doctors"""
        doctor_lower = doctor.lower()
        
        if "smith" in doctor_lower:
            return "Dr. Smith"
        elif "johnson" in doctor_lower:
            return "Dr. Johnson"
        else:
            return doctor  # Return as-is if no match
    
    async def get_available_slots(self, doctor: str, date: str) -> List[str]:
        """Get available time slots for a doctor on a specific date"""
        # This would typically query a database
        # For demo purposes, return sample slots
        sample_slots = [
            "09:00", "09:30", "10:00", "10:30", "11:00", 
            "11:30", "14:00", "14:30", "15:00", "15:30", "16:00"
        ]
        
        # Filter based on doctor availability
        if "Dr. Johnson" in doctor:
            # Dr. Johnson works Tue, Thu, Sat 10AM-4PM
            return ["10:00", "10:30", "11:00", "11:30", "14:00", "14:30", "15:00", "15:30"]
        
        return sample_slots