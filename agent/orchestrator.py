import asyncio
from typing import Dict, Any

from agent.llm import AssistanLLM
from agent.github import GitHubAgent

class ResolvAIOrchestrator:
    def __init__(self):
        self.llm = AssistanLLM()
        self.github = GitHubAgent()

    async def run_agent_loop(self, repo_url: str, error_message: str, stack_trace: str, log_callback=None) -> Dict[str, Any]:
        """
        The core workflow of the Auto-Healing DevOps Agent.
        repo_url is expected to be something like 'owner/repo' or a full url.
        """
        async def log(msg):
            print(msg)
            if log_callback:
                await log_callback(msg)

        # Parse owner/repo from URL if full URL is provided
        repo_name = repo_url.replace("https://github.com/", "")
        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]

        # Step 1: LLM analyzes stack trace to find the broken file
        await log(f"[*] Analyzing stack trace for {repo_name}...")
        broken_file_path = await self.llm.identify_broken_file(error_message, stack_trace)
        await log(f"[+] Identified broken file: {broken_file_path}")

        # Step 2: Fetch the file from GitHub
        await log(f"[*] Fetching `{broken_file_path}` from GitHub...")
        try:
            original_code = self.github.get_file_content(repo_name, broken_file_path)
            await log(f"[+] Successfully fetched {len(original_code)} bytes.")
        except Exception as e:
            await log(f"[-] Fetch Error: {str(e)}")
            return {"status": "failed", "step": "fetch_code", "message": f"Could not find or fetch {broken_file_path}: {str(e)}"}

        # Step 3: Fast-forward the code to the LLM to generate a fix
        await log(f"[*] Generating fix using Gemini 2.5 Flash...")
        fixed_code = await self.llm.generate_code_fix(
            file_path=broken_file_path,
            file_content=original_code,
            error_message=error_message,
            stack_trace=stack_trace
        )
        await log(f"[+] Fix generated successfully!")

        # Step 4: Commit the change and create a Pull Request
        await log(f"[*] Creating PR on GitHub...")
        try:
            pr_url = self.github.create_fix_pr(
                repo_name=repo_name,
                file_path=broken_file_path,
                new_content=fixed_code,
                commit_message=f"Fix {error_message}",
                issue_description=f"**Error:**\n```\n{error_message}\n```\n**Stack Trace Snippet:**\n```\n{stack_trace[:300]}...\n```"
            )
            await log(f"[SUCCESS] PR Created: {pr_url}")
            return {
                "status": "success",
                "pr_url": pr_url,
                "fixed_file": broken_file_path
            }
        except Exception as e:
            await log(f"[-] PR Error: {str(e)}")
            return {"status": "failed", "step": "create_pr", "message": f"Failed to create PR: {str(e)}"}
