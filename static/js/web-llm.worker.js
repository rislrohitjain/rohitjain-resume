// Dedicated ES Module Web Worker for @mlc-ai/web-llm browser inference.
// Runs 100% locally on the client GPU via WebGPU without calling Python/Ollama/PostgreSQL.

let webllm = null;
let engine = null;
let activeModelId = 'SmolLM2-360M-Instruct-q4f16_1-MLC';

async function ensureWebLLM() {
  if (webllm) return webllm;
  const cdnCandidates = [
    'https://esm.run/@mlc-ai/web-llm',
    'https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.79/+esm',
    'https://esm.sh/@mlc-ai/web-llm@0.2.79'
  ];
  let lastErr = null;
  for (const url of cdnCandidates) {
    try {
      webllm = await import(url);
      return webllm;
    } catch (err) {
      lastErr = err;
    }
  }
  throw new Error(`Unable to load @mlc-ai/web-llm module: ${lastErr?.message || lastErr}`);
}

async function safeCheckModelCache(lib, modelId) {
  if (!lib || typeof lib.hasModelInCache !== 'function') return false;
  try {
    return Boolean(await lib.hasModelInCache(modelId));
  } catch (_) {
    return false;
  }
}

async function clearBrowserModelCaches(lib, modelId) {
  let deleted = false;
  if (lib && typeof lib.deleteModelAllInfoInCache === 'function') {
    try {
      await lib.deleteModelAllInfoInCache(modelId);
      deleted = true;
    } catch (_) {}
  }
  if (typeof caches !== 'undefined') {
    const keys = await caches.keys();
    for (const key of keys) {
      if (key.toLowerCase().includes('webllm') || key.toLowerCase().includes('mlc')) {
        await caches.delete(key);
        deleted = true;
      }
    }
  }
  if (typeof indexedDB !== 'undefined' && typeof indexedDB.databases === 'function') {
    try {
      const dbs = await indexedDB.databases();
      for (const dbInfo of dbs) {
        if (dbInfo.name && (dbInfo.name.includes('webllm') || dbInfo.name.includes('mlc'))) {
          indexedDB.deleteDatabase(dbInfo.name);
          deleted = true;
        }
      }
    } catch (_) {}
  }
  return deleted;
}

self.onmessage = async (event) => {
  const { type, requestId, payload } = event.data || {};
  try {
    if (type === 'check_cache') {
      const modelId = payload?.modelId || activeModelId;
      const lib = await ensureWebLLM();
      const cached = await safeCheckModelCache(lib, modelId);
      self.postMessage({ type: 'cache_status', requestId, payload: { cached, modelId } });
      return;
    }

    if (type === 'init') {
      const modelId = payload?.modelId || activeModelId;
      activeModelId = modelId;
      const lib = await ensureWebLLM();

      const wasCached = await safeCheckModelCache(lib, modelId);
      self.postMessage({ type: 'cache_status', requestId, payload: { cached: wasCached, modelId } });

      let shaderPhaseSignaled = false;
      const tStart = performance.now();

      engine = await lib.CreateMLCEngine(modelId, {
        initProgressCallback: (report) => {
          const progress = typeof report?.progress === 'number' ? report.progress : 0;
          const text = report?.text || 'Initializing WebLLM...';
          const isShaderStep =
            progress >= 0.99 ||
            /finish loading|loading gpu|shader|compile|pipeline/i.test(text);

          if (isShaderStep && !shaderPhaseSignaled) {
            shaderPhaseSignaled = true;
            self.postMessage({
              type: 'phase_transition',
              requestId,
              payload: { stage: 'shader_compile', text }
            });
          }

          self.postMessage({
            type: 'init_progress',
            requestId,
            payload: {
              progress,
              text,
              timeElapsed: report?.timeElapsed || 0,
              cached: wasCached
            }
          });
        }
      });

      const elapsedMs = Math.round(performance.now() - tStart);
      self.postMessage({
        type: 'init_done',
        requestId,
        payload: { modelId, wasCached, elapsedMs }
      });
      return;
    }

    if (type === 'chat') {
      if (!engine) {
        throw new Error('WebLLM engine is not initialized yet.');
      }
      const messages = payload?.messages || [];
      const temperature = typeof payload?.temperature === 'number' ? payload.temperature : 0.15;
      const topP = typeof payload?.topP === 'number' ? payload.topP : 0.90;
      const maxTokens = typeof payload?.maxTokens === 'number' ? payload.maxTokens : 350;
      const repetitionPenalty = typeof payload?.repetitionPenalty === 'number' ? payload.repetitionPenalty : 1.08;

      const t0 = performance.now();
      let fullText = '';
      let usage = null;

      const asyncChunks = await engine.chat.completions.create({
        messages,
        temperature,
        top_p: topP,
        max_tokens: maxTokens,
        repetition_penalty: repetitionPenalty,
        stream: true,
        stream_options: { include_usage: true }
      });

      for await (const chunk of asyncChunks) {
        const delta = chunk?.choices?.[0]?.delta?.content || '';
        if (delta) {
          fullText += delta;
          self.postMessage({
            type: 'chat_chunk',
            requestId,
            payload: { delta, fullText }
          });
        }
        if (chunk?.usage) {
          usage = chunk.usage;
        }
      }

      const latencyMs = Math.max(1, Math.round(performance.now() - t0));
      let tokensPerSec = 0;
      const inputStr = (messages || []).map((m) => String(m?.content || '')).join('\n');
      const estPromptTokens = inputStr ? Math.max(1, Math.ceil(inputStr.length / 4)) : 0;
      const estCompletionTokens = fullText ? Math.max(1, Math.ceil(fullText.length / 4)) : 0;
      const hasUsage = Boolean(usage && (Number(usage.prompt_tokens || 0) > 0 || Number(usage.completion_tokens || 0) > 0));
      let promptTokens = Number(usage?.prompt_tokens || 0) || estPromptTokens;
      let completionTokens = Number(usage?.completion_tokens || 0) || estCompletionTokens;
      let totalTokens = Number(usage?.total_tokens || 0) || (promptTokens + completionTokens);
      const tokenSource = hasUsage ? 'exact' : 'estimated';
      if (usage?.extra?.decode_tokens_per_s) {
        tokensPerSec = Number(usage.extra.decode_tokens_per_s.toFixed(1));
      } else if (completionTokens > 0) {
        tokensPerSec = Number(((completionTokens / latencyMs) * 1000).toFixed(1));
      }

      self.postMessage({
        type: 'chat_done',
        requestId,
        payload: {
          fullText,
          latencyMs,
          tokensPerSec,
          promptTokens,
          completionTokens,
          totalTokens,
          tokenSource
        }
      });
      return;
    }

    if (type === 'abort') {
      if (engine && typeof engine.interruptGenerate === 'function') {
        engine.interruptGenerate();
      }
      self.postMessage({ type: 'aborted', requestId });
      return;
    }

    if (type === 'clear_cache') {
      const modelId = payload?.modelId || activeModelId;
      if (engine && typeof engine.unload === 'function') {
        try { await engine.unload(); } catch (_) {}
      }
      engine = null;
      let lib = null;
      try { lib = await ensureWebLLM(); } catch (_) {}
      const cleared = await clearBrowserModelCaches(lib, modelId);
      self.postMessage({ type: 'cache_cleared', requestId, payload: { cleared, modelId } });
      return;
    }
  } catch (err) {
    self.postMessage({
      type: 'error',
      requestId,
      payload: {
        message: err?.message || String(err)
      }
    });
  }
};
