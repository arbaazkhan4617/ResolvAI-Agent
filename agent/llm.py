import os
import google.generativeai as genai

class AssistanLLM:
    def __init__(self):
        # Initializes the Gemini client using GEMINI_API_KEY from environment
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        self.model = genai.GenerativeModel('gemini-3.1-flash-lite-preview')

    async def extract_error_from_logs(self, log_content: str) -> dict:
        prompt = f"""
        Extract the most recent exception or error from this raw log file content.
        Return it strictly as a JSON object with two keys:
        - "error_message": the single-line description of the error (e.g., 'NullPointerException: ...')
        - "stack_trace": the full stack trace text.
        If no error is found, return {{"error_message": "", "stack_trace": ""}}.
        Raw Logs:
        ```
        {log_content[-5000:]} 
        ```
        Return ONLY valid JSON.
        """
        response = await self.model.generate_content_async(prompt)
        text = response.text.replace('```json', '').replace('```', '').strip()
        import json
        try:
            return json.loads(text)
        except Exception:
            return {"error_message": "", "stack_trace": ""}

    async def identify_broken_file(self, error_message: str, stack_trace: str) -> str:
        """
        Analyzes the stack trace and returns just the file path that is likely causing the issue.
        We ask the LLM to output ONLY the file path so we can parse it easily.
        """
        prompt = f"""
You are an expert Site Reliability Engineer debugging an application.
An error occurred in production.

Error Message: {error_message}
Stack Trace:
{stack_trace}

Based on this trace, what is the relative file path of the source code file that needs to be fixed?
Provide ONLY the exact relative file path (e.g., 'src/main/java/com/app/PaymentService.java') and nothing else. No markdown, no quotes.
"""
        response = await self.model.generate_content_async(prompt)
        return response.text.strip()

    async def generate_code_fix(self, file_path: str, file_content: str, error_message: str, stack_trace: str) -> str:
        """
        Generates the patched source code that fixes the given error.
        """
        prompt = f"""
You are an expert senior software engineer. 
An error occurred in production originating from the file `{file_path}`.

Error Message: {error_message}
Stack Trace:
{stack_trace}

Here is the current content of `{file_path}`:
```
{file_content}
```

Please fix the error. Return the ENTIRE updated file content.
Ensure you return ONLY the full fixed file content, with NO markdown code blocks, NO explanations, and NO surrounding text. 
Just the raw code that can be saved directly to the file.
"""
        response = await self.model.generate_content_async(prompt)
        # Sometimes models still output markdown code blocks despite instructions, 
        # so we strip them just in case.
        code = response.text.strip()
        if code.startswith("```"):
            lines = code.split("\n")
            if lines[0].startswith("```"): lines = lines[1:]
            if lines[-1].startswith("```"): lines = lines[:-1]
            code = "\n".join(lines)
        return code
