# OWASP Top 10 for LLM Applications 2025: audit checklist

Source: https://genai.owasp.org/llm-top-10/ (2025 edition, checked 13/12/2026). A 2026 edition is published at genai.owasp.org/top-10-for-llm-applications-2026/ with reordered items and a new "Hidden Context Exposure" (LLM08:2026); check it when the project is LLM-heavy.

## LLM01:2025 Prompt Injection
- User input, retrieved documents, web pages and tool output are treated as untrusted data, kept separate from instructions; the model cannot trigger privileged actions from injected text alone.

## LLM02:2025 Sensitive Information Disclosure
- No secrets or unnecessary personal data in prompts, context or training data; output filtered for sensitive data.

## LLM03:2025 Supply Chain
- Models, datasets, adapters and AI packages come from trusted sources, pinned and verified.

## LLM04:2025 Data and Model Poisoning
- Training/fine-tuning/RAG data sources vetted and access-controlled.

## LLM05:2025 Improper Output Handling
- Model output validated/encoded before reaching HTML, SQL, shell, file paths or other systems.

## LLM06:2025 Excessive Agency
- Tools have least privilege; destructive or external actions need human confirmation; scope limited per task.

## LLM07:2025 System Prompt Leakage
- System prompts contain no secrets or security controls that would break if revealed.

## LLM08:2025 Vector and Embedding Weaknesses
- Vector store access-controlled per user/tenant; untrusted documents cannot poison retrieval for others.

## LLM09:2025 Misinformation
- Answers grounded in sources where accuracy matters; users told when content is AI-generated; critical outputs reviewed.

## LLM10:2025 Unbounded Consumption
- Limits on tokens, requests, cost and concurrency per user; timeouts.
