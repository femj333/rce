// addon.cc
#include <node.h>
#include <v8.h>
#include <cstdio>

using v8::FunctionCallbackInfo;
using v8::Isolate;
using v8::Local;
using v8::StackFrame;
using v8::StackTrace;
using v8::String;
using v8::Value;

static char g_last[1024];
static const int kDepth = 3;

// empty native function for baseline measurement of cost of making native function call w/o stack inspection
void Bare(const FunctionCallbackInfo<Value>& args) {}

// collects function name, script name, line number, converts into readable string like:
// existsSync@node:fs:42 < handleRequest@app.js:42
static void Capture(const FunctionCallbackInfo<Value>& args) {
    Isolate* isolate = args.GetIsolate();
    // asks v8 to retrieve current JS call stack
    // depth controls how many frames (frame is one function in the call stack)
    Local<StackTrace> st = StackTrace::CurrentStackTrace(isolate, kDepth);
    int n = st->GetFrameCount();
    size_t off = 0;
    g_last[0] = 0;

    for (int i = 0; i < n && off < sizeof(g_last) - 1; i++) {
        Local<StackFrame> f = st->GetFrame(isolate, i);
        // gets JS function name
        String::Utf8Value fn(isolate, f->GetFunctionName());
        // gets source file name
        String::Utf8Value sc(isolate, f->GetScriptName());
        // formats to readable text
        off += snprintf(g_last + off, sizeof(g_last) - off, "%s%s@%s:%d",
                        i ? " < " : "", *fn ? *fn : "?", *sc ? *sc : "?",
                        f->GetLineNumber()); // gets line number
    }
}

void Last(const FunctionCallbackInfo<Value>& args) {
    args.GetReturnValue().Set(
        String::NewFromUtf8(args.GetIsolate(), g_last).ToLocalChecked());
}

NODE_MODULE_INIT() {
    NODE_SET_METHOD(exports, "bare", Bare);
    NODE_SET_METHOD(exports, "capture", Capture);
    NODE_SET_METHOD(exports, "last", Last);
}