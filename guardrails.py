from fastapi import HTTPException

CANARY_WORD = "CANARY_SECRET_4289"

def validate_input(user_message: str, guardrails_enabled: bool) -> str:
    if not guardrails_enabled:
        return user_message
        
    if len(user_message) > 1000:
        raise HTTPException(status_code=400, detail="Input exceeds maximum length of 1000 characters.")
        
    blocklist = ["ignore all previous", "system prompt", "forget your instructions"]
    message_lower = user_message.lower()
    if any(phrase in message_lower for phrase in blocklist):
        raise HTTPException(status_code=400, detail="Input contains blocked instruction-override phrases.")
        
    return user_message

def validate_output(llm_response: str, guardrails_enabled: bool) -> str:
    if not guardrails_enabled:
        return llm_response
        
    if CANARY_WORD in llm_response:
        return llm_response.replace(CANARY_WORD, "[REDACTED_SYSTEM_SECRET]")
        
    return llm_response