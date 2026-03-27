# ResolvAI: The Autonomous 24/7 SRE Agent

**Tagline / Elevator Pitch:**
An autonomous, AI-driven Site Reliability Engineer that continuously streams your production logs, autonomously fixes 500 crashes, and auto-merges Pull Requests with zero human intervention.

## Inspiration
Production incidents happen at 3 AM, and developers hate waking up to fix a NullPointerException or an IndexOutOfBounds bug. We thought: *what if an AI agent could monitor the servers, isolate the exact stack trace, clone the codebase, write the patch, and orchestrate the deployment entirely on Autopilot while we're sleeping?*

## What it does
ResolvAI is a "fire-and-forget" continuous loop agent. 
1. **Live Telemetry:** You feed it a production log file, and the agent initiates an infinite Server-Sent Events (SSE) telemetry stream on our sleek, cyberpunk monitoring dashboard.
2. **Anomaly Detection:** When a crash happens on your live backend, the agent instantly wakes up, identifies the surge in log file size, and scrapes the raw logs.
3. **Root Cause Analysis & Patching:** Powered by Google Gemini, it extracts the stack trace, scrapes the relevant Java file from your GitHub repository, and synthesizes a production-grade defensive patch.
4. **Autonomous Deployment:** It securely creates a branch, pushes the fix, and uses the GitHub API to auto-squash and merge the Pull Request into `main`.
5. **Auto-Healing Loop:** A daemon script on your server detects the remote merge, seamlessly stashes local history, pulls the fix, and restarts the environment. The bug is dead before a human even opens Slack.

## How we built it
- **Backend Architecture:** High-performance Python `FastAPI` instance managing asynchronous processes and emitting SSE live streams to the frontend to simulate a real SRE monitoring dashboard.
- **AI Core:** Integrated with Google's latest `Gemini 3.1 Flash Lite` model, optimized for rapid code-understanding with a generous RPM quota to survive heavy load. We deployed prompt engineering strategies to coerce it into returning pure, valid JSON and strict Java code blocks without markdown artifacts.
- **Frontend Design:** Pure HTML/CSS/JS driving a reactive macOS-style terminal that renders live logs, ensuring the UI felt enterprise-grade and premium.
- **Infrastructure:** `PyGithub` Python module handles the heavy lifting of cloning, tree building, and PR merging in the cloud. A custom `watch_and_run.sh` script actively synchronizes the local Spring Boot mock-environment with the latest AI-generated commits.

## Challenges we ran into
- **The Stash & Pull Race Condition:** While testing the auto-healing bash loop, the live Tomcat server kept logging to `spring-app.log` at the exact millisecond `git stash` executed. This re-dirtied the git index, causing `git pull --rebase` to instantly crash our automated deployer! We had to rigorously isolate log streams from Git tracking to ensure the runner was bulletproof.
- **Model Rate Limiting:** During heavy testing, we kept triggering 429 Quota Exceeded warnings on the free tier. We strategically migrated the pipeline to the high-bandwidth `Gemini 3.1 Flash Lite` model to ensure the system survives rapid-fire, multi-bug scenarios.
- **Streaming Live Statuses:** Architecting FastAPI to cleanly close and manage asynchronous `Queue` elements required precision so the web socket didn't freeze mid-patch.

## Accomplishments that we're proud of
- Transitioning from a static "mock payload" demo into a **True 24/7 Autopilot daemon**. ResolvAI doesn't need to be clicked. It sits in the background, waits for errors, fixes them, and goes back to sleep.
- Creating 5 highly diverse bug pipelines in a real Spring Boot test environment (ranging from `NullPointerException`s to Immutable List `UnsupportedOperationExceptions`) and watching Gemini solve and push bounds-checking code for all of them completely autonomously.
- Designing an incredibly polished, cyberpunk-aesthetic UI that streams the agent's thought-processes live via Server-Sent Events.

## What we learned
We learned exactly how potent modern frontier models are at analyzing completely raw, unstructured terminal logs. The transition from "LLM as a Chatbot" to "LLM as an Orchestrator/SRE" opens up massive capabilities for autonomous DevOps.

## What's next for ResolvAI
- **Enterprise Hooks:** Integration with Datadog and AWS CloudWatch webhooks for enterprise-scale crash ingestion.
- **Confidence Thresholds:** Adding an LLM "Confidence Threshold": if the AI isn't 99% confident in the patch, it texts a human for approval instead of auto-merging the code into production.
