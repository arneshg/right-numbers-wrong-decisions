// actx: residual-stream extraction and single-position interventions for a GGUF model, through llama.cpp.
//
// For every prompt the tool evaluates the tokens (reusing the key-value cache of the token prefix shared with the
// previous prompt) and, AT THE LAST TOKEN ONLY,
//   * records the residual stream after every layer (graph tensors "l_out-<layer>", width n_embd), and
//   * optionally changes the residual stream after ONE layer: adds alpha times a vector, or replaces it,
// then writes the next-token probabilities of chosen candidate tokens.
//
// The last token is always evaluated in a batch of its own, so an intervention touches exactly one position and
// the cached prefix is never computed under an intervention. After an intervention the last position is dropped
// from the cache.
//
// Build (macOS, Homebrew llama.cpp):
//   clang++ -std=c++17 -O2 -Wno-deprecated-declarations tools/actx.cpp -I/opt/homebrew/include \
//       -L/opt/homebrew/lib -lllama -lggml -lggml-base -o tools/actx
//
// Usage:
//   actx --model M.gguf --prompts P.txt --out PREFIX --tokens " true| false"
//        [--mode none|add|replace] [--layer L | --layers L1,L2,...] [--alpha A] [--vec V.f32] [--vec-per-prompt]
//        [--no-acts] [--n-ctx 4096] [--ngl 99]
//
// --layers runs the whole prompt file once per listed layer with one model load (a layer sweep of an intervention).
// The vector file then holds one block per listed layer, in that order; each block is one vector, or one vector per
// prompt with --vec-per-prompt. The table gets a "layer" column and no activations are saved.
//
// Prompt file: records of the form "### <id> <n_bytes>\n<n_bytes of text>\n". The text is tokenised with special
// tokens parsed and the beginning-of-sequence token added, as the llama.cpp server does for a raw completion.
//
// Outputs: PREFIX.tsv (one row per prompt: id, n_tokens, n_evaluated, top token, candidate probabilities) and,
// unless --no-acts, PREFIX.f32 (float32, n_prompts x n_layer x n_embd) with PREFIX.shape (three integers).

#include "llama.h"
#include "ggml.h"
#include "ggml-backend.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

struct Hook {
    bool active = false;
    int n_embd = 0;
    int n_layer = 0;
    std::vector<float> acts;   // n_layer x n_embd, last token of the current prompt
    std::vector<char> seen;    // which layers were recorded
    int mode = 0;              // 0 none, 1 add, 2 replace
    int layer = -1;
    float alpha = 1.0f;
    const float * vec = nullptr;
    std::vector<float> buf;
    long n_applied = 0;
};

static bool cb_eval(struct ggml_tensor * t, bool ask, void * ud) {
    Hook * h = (Hook *) ud;
    const bool wanted = h->active && strncmp(t->name, "l_out-", 6) == 0;
    if (ask) return wanted;
    if (!wanted) return true;
    const int il = atoi(t->name + 6);
    if (il < 0 || il >= h->n_layer || t->type != GGML_TYPE_F32 || t->ne[0] != h->n_embd) return true;
    const size_t nbytes = (size_t) h->n_embd * sizeof(float);
    const size_t off = (size_t) (t->ne[1] - 1) * nbytes;  // last token of the batch
    if (h->mode != 0 && il == h->layer && h->vec != nullptr) {
        ggml_backend_tensor_get(t, h->buf.data(), off, nbytes);
        if (h->mode == 1) {
            for (int i = 0; i < h->n_embd; i++) h->buf[i] += h->alpha * h->vec[i];
        } else {
            for (int i = 0; i < h->n_embd; i++) h->buf[i] = h->vec[i];
        }
        ggml_backend_tensor_set(t, h->buf.data(), off, nbytes);
        h->n_applied++;
    }
    ggml_backend_tensor_get(t, h->acts.data() + (size_t) il * h->n_embd, off, nbytes);
    h->seen[il] = 1;
    return true;
}

static void quiet_log(enum ggml_log_level level, const char * text, void *) {
    if (level >= GGML_LOG_LEVEL_ERROR) fputs(text, stderr);
}

static std::vector<llama_token> tokenize(const llama_vocab * vocab, const std::string & text, bool add_special) {
    std::vector<llama_token> out(text.size() + 16);
    int n = llama_tokenize(vocab, text.c_str(), (int32_t) text.size(), out.data(), (int32_t) out.size(), add_special, true);
    if (n < 0) {
        out.resize(-n);
        n = llama_tokenize(vocab, text.c_str(), (int32_t) text.size(), out.data(), (int32_t) out.size(), add_special, true);
    }
    out.resize(std::max(n, 0));
    return out;
}

static std::string piece(const llama_vocab * vocab, llama_token tok) {
    char buf[256];
    int n = llama_token_to_piece(vocab, tok, buf, sizeof(buf), 0, true);
    std::string s(buf, std::max(n, 0));
    for (auto & c : s) if (c == '\t' || c == '\n' || c == '\r') c = ' ';
    return s;
}

static bool decode_range(llama_context * ctx, const std::vector<llama_token> & toks, int from, int to, bool want_logits, int n_batch) {
    for (int start = from; start < to; start += n_batch) {
        const int n = std::min(n_batch, to - start);
        llama_batch b = llama_batch_init(n, 0, 1);
        for (int i = 0; i < n; i++) {
            b.token[i] = toks[start + i];
            b.pos[i] = start + i;
            b.n_seq_id[i] = 1;
            b.seq_id[i][0] = 0;
            b.logits[i] = (want_logits && start + i == to - 1) ? 1 : 0;
        }
        b.n_tokens = n;
        const int rc = llama_decode(ctx, b);
        llama_batch_free(b);
        if (rc != 0) { fprintf(stderr, "llama_decode failed with %d\n", rc); return false; }
    }
    return true;
}

int main(int argc, char ** argv) {
    std::string model_path, prompts_path, out_prefix, tokens_arg, vec_path, mode = "none";
    int layer = -1, n_ctx = 4096, ngl = 99;
    float alpha = 1.0f;
    bool vec_per_prompt = false, save_acts = true;
    std::vector<int> layer_list;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        auto next = [&]() -> std::string { if (i + 1 >= argc) { fprintf(stderr, "missing value for %s\n", a.c_str()); exit(2); } return argv[++i]; };
        if (a == "--model") model_path = next();
        else if (a == "--prompts") prompts_path = next();
        else if (a == "--out") out_prefix = next();
        else if (a == "--tokens") tokens_arg = next();
        else if (a == "--mode") mode = next();
        else if (a == "--layer") layer = atoi(next().c_str());
        else if (a == "--layers") {
            std::string v = next();
            for (size_t p = 0; p <= v.size(); ) {
                size_t q = v.find(',', p);
                if (q == std::string::npos) q = v.size();
                if (q > p) layer_list.push_back(atoi(v.substr(p, q - p).c_str()));
                p = q + 1;
            }
        }
        else if (a == "--alpha") alpha = (float) atof(next().c_str());
        else if (a == "--vec") vec_path = next();
        else if (a == "--vec-per-prompt") vec_per_prompt = true;
        else if (a == "--no-acts") save_acts = false;
        else if (a == "--n-ctx") n_ctx = atoi(next().c_str());
        else if (a == "--ngl") ngl = atoi(next().c_str());
        else { fprintf(stderr, "unknown argument %s\n", a.c_str()); return 2; }
    }
    if (model_path.empty() || prompts_path.empty() || out_prefix.empty()) { fprintf(stderr, "need --model, --prompts and --out\n"); return 2; }
    const int imode = mode == "add" ? 1 : mode == "replace" ? 2 : 0;
    if (mode != "none" && imode == 0) { fprintf(stderr, "unknown mode %s\n", mode.c_str()); return 2; }
    const bool sweep = !layer_list.empty();
    if (sweep && imode == 0) { fprintf(stderr, "--layers is for interventions (--mode add or replace)\n"); return 2; }
    if (sweep) save_acts = false;
    if (!sweep) layer_list.push_back(layer);
    if (imode != 0 && (layer_list[0] < 0 || vec_path.empty())) { fprintf(stderr, "an intervention needs --layer or --layers, and --vec\n"); return 2; }

    // prompts
    std::vector<std::string> ids, prompts;
    {
        FILE * f = fopen(prompts_path.c_str(), "rb");
        if (!f) { perror("prompts"); return 2; }
        char head[512];
        while (fgets(head, sizeof(head), f)) {
            char id[400]; long nb = -1;
            if (sscanf(head, "### %399s %ld", id, &nb) != 2 || nb < 0) { fprintf(stderr, "bad record header: %s", head); return 2; }
            std::string text((size_t) nb, '\0');
            if (fread(text.data(), 1, (size_t) nb, f) != (size_t) nb) { fprintf(stderr, "short read for %s\n", id); return 2; }
            fgetc(f);  // the newline after the text
            ids.emplace_back(id);
            prompts.push_back(std::move(text));
        }
        fclose(f);
    }
    fprintf(stderr, "prompts: %zu\n", prompts.size());

    llama_log_set(quiet_log, nullptr);
    llama_backend_init();
    llama_model_params mp = llama_model_default_params();
    mp.n_gpu_layers = ngl;
    mp.lazy_mode = LLAMA_LAZY_MODE_ON;
    llama_model * model = llama_model_load_from_file(model_path.c_str(), mp);
    if (!model) { fprintf(stderr, "cannot load model\n"); return 1; }
    const llama_vocab * vocab = llama_model_get_vocab(model);
    const int n_vocab = llama_vocab_n_tokens(vocab);

    Hook hook;
    hook.n_embd = llama_model_n_embd(model);
    hook.n_layer = llama_model_n_layer(model);
    hook.acts.assign((size_t) hook.n_layer * hook.n_embd, 0.0f);
    hook.seen.assign(hook.n_layer, 0);
    hook.buf.assign(hook.n_embd, 0.0f);
    hook.mode = imode;
    hook.layer = layer;
    hook.alpha = alpha;

    std::vector<float> vecs;
    if (imode != 0) {
        FILE * f = fopen(vec_path.c_str(), "rb");
        if (!f) { perror("vec"); return 2; }
        fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
        vecs.resize((size_t) sz / sizeof(float));
        if (fread(vecs.data(), sizeof(float), vecs.size(), f) != vecs.size()) { fprintf(stderr, "short read of vectors\n"); return 2; }
        fclose(f);
        const size_t want = (size_t) hook.n_embd * (vec_per_prompt ? prompts.size() : 1) * layer_list.size();
        if (vecs.size() != want) { fprintf(stderr, "vector file has %zu floats, expected %zu\n", vecs.size(), want); return 2; }
        for (int l : layer_list) if (l < 0 || l >= hook.n_layer) { fprintf(stderr, "layer %d out of range\n", l); return 2; }
    }

    const int n_batch = 2048;
    llama_context_params cp = llama_context_default_params();
    cp.n_ctx = n_ctx;
    cp.n_batch = n_batch;
    cp.n_ubatch = 512;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    cp.swa_full = true;   // needed to cut the cache back to a shared prefix
    cp.cb_eval = cb_eval;
    cp.cb_eval_user_data = &hook;
    llama_context * ctx = llama_init_from_model(model, cp);
    if (!ctx) { fprintf(stderr, "cannot create context\n"); return 1; }

    // candidate tokens: each must be exactly one token
    std::vector<std::string> cand_text;
    std::vector<llama_token> cand;
    for (size_t p = 0; p <= tokens_arg.size(); ) {
        size_t q = tokens_arg.find('|', p);
        if (q == std::string::npos) q = tokens_arg.size();
        std::string s = tokens_arg.substr(p, q - p);
        if (!s.empty()) {
            auto t = tokenize(vocab, s, false);
            if (t.size() != 1) { fprintf(stderr, "candidate '%s' is %zu tokens, need exactly 1\n", s.c_str(), t.size()); return 2; }
            cand_text.push_back(s); cand.push_back(t[0]);
        }
        p = q + 1;
    }

    FILE * tsv = fopen((out_prefix + ".tsv").c_str(), "w");
    FILE * bin = save_acts ? fopen((out_prefix + ".f32").c_str(), "wb") : nullptr;
    if (!tsv || (save_acts && !bin)) { perror("output"); return 2; }
    fprintf(tsv, sweep ? "id\tlayer\tn_tokens\tn_evaluated\ttop_id\ttop_piece\ttop_p" : "id\tn_tokens\tn_evaluated\ttop_id\ttop_piece\ttop_p");
    for (auto & s : cand_text) fprintf(tsv, "\tp[%s]", s.c_str());
    fprintf(tsv, "\n");

    std::vector<llama_token> prev;
    std::vector<double> probs(n_vocab);
    llama_memory_t mem = llama_get_memory(ctx);
    const size_t block = (size_t) hook.n_embd * (vec_per_prompt ? prompts.size() : 1);  // floats per listed layer
    for (size_t li = 0; li < layer_list.size(); li++) {
    hook.layer = layer_list[li];
    if (sweep) fprintf(stderr, "layer %d\n", hook.layer);
    for (size_t k = 0; k < prompts.size(); k++) {
        std::vector<llama_token> toks = tokenize(vocab, prompts[k], true);
        const int n = (int) toks.size();
        if (n < 2 || n >= n_ctx) { fprintf(stderr, "prompt %s has %d tokens (context %d): refusing\n", ids[k].c_str(), n, n_ctx); return 1; }
        int c = 0;
        while (c < n - 1 && c < (int) prev.size() && prev[c] == toks[c]) c++;
        if (!llama_memory_seq_rm(mem, 0, c, -1)) { llama_memory_clear(mem, true); c = 0; }
        hook.active = false;
        if (!decode_range(ctx, toks, c, n - 1, false, n_batch)) return 1;
        std::fill(hook.seen.begin(), hook.seen.end(), 0);
        hook.vec = imode == 0 ? nullptr : vecs.data() + li * block + (vec_per_prompt ? k * (size_t) hook.n_embd : 0);
        hook.active = true;
        if (!decode_range(ctx, toks, n - 1, n, true, n_batch)) return 1;
        hook.active = false;
        if (std::count(hook.seen.begin(), hook.seen.end(), 1) != hook.n_layer) {
            fprintf(stderr, "prompt %s: only %ld of %d layers were observed\n", ids[k].c_str(), (long) std::count(hook.seen.begin(), hook.seen.end(), 1), hook.n_layer);
            return 1;
        }
        const float * logits = llama_get_logits_ith(ctx, -1);
        float mx = logits[0]; int arg = 0;
        for (int i = 1; i < n_vocab; i++) if (logits[i] > mx) { mx = logits[i]; arg = i; }
        double z = 0.0;
        for (int i = 0; i < n_vocab; i++) { probs[i] = std::exp((double) logits[i] - mx); z += probs[i]; }
        if (sweep) fprintf(tsv, "%s\t%d\t%d\t%d\t%d\t%s\t%.8g", ids[k].c_str(), hook.layer, n, n - c, arg, piece(vocab, arg).c_str(), probs[arg] / z);
        else fprintf(tsv, "%s\t%d\t%d\t%d\t%s\t%.8g", ids[k].c_str(), n, n - c, arg, piece(vocab, arg).c_str(), probs[arg] / z);
        for (auto t : cand) fprintf(tsv, "\t%.8g", probs[t] / z);
        fprintf(tsv, "\n");
        fflush(tsv);
        if (bin) fwrite(hook.acts.data(), sizeof(float), hook.acts.size(), bin);
        prev = toks;
        if (imode != 0) {  // the last position was computed under an intervention: do not let it be reused
            llama_memory_seq_rm(mem, 0, n - 1, -1);
            prev.resize(n - 1);
        }
        if ((k + 1) % 50 == 0 || k + 1 == prompts.size()) fprintf(stderr, "  %zu/%zu\n", k + 1, prompts.size());
    }
    }
    fclose(tsv);
    if (bin) {
        fclose(bin);
        FILE * sh = fopen((out_prefix + ".shape").c_str(), "w");
        fprintf(sh, "%zu %d %d\n", prompts.size(), hook.n_layer, hook.n_embd);
        fclose(sh);
    }
    if (imode != 0) fprintf(stderr, "interventions applied: %ld\n", hook.n_applied);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    return 0;
}
