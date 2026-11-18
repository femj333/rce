// addon2.cc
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
static volatile long g_sink = 0;

// empty native function for baseline measurement of cost of making native function call w/o stack inspection
void Bare(const FunctionCallbackInfo<Value>& args) {}

// collects function name, script name, line number, converts into readable string like:
// existsSync@node:fs:42 < handleRequest@app.js:42
static void CaptureStr(const FunctionCallbackInfo<Value>& args, int depth) {
    Isolate* isolate = args.GetIsolate();
    // asks v8 to retrieve current JS call stack
    // depth controls how many frames (frame is one function in the call stack)
    Local<StackTrace> st = StackTrace::CurrentStackTrace(isolate, depth);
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

// captures 3 frames
void CaptureStr3(const FunctionCallbackInfo<Value>& args) {
    CaptureStr(args, 3);
}

// collects numerical identifiers (script id, line number, column number) instead of converting info into readable
// strings
void CaptureIds(const FunctionCallbackInfo<Value>& args, int depth) {
    Isolate* isolate = args.GetIsolate();
    Local<StackTrace> st = StackTrace::CurrentStackTrace(isolate, depth);
    int n = st->GetFrameCount();

    for (int i = 0; i < n; i++) {
        Local<StackFrame> f = st->GetFrame(isolate, i);
        g_sink = g_sink + f->GetScriptId() * 31 + f->GetLineNumber() * 7 + f->GetColumn();
    }
}

// captures 1 frame
void CaptureIds1(const FunctionCallbackInfo<Value>& args) {
    CaptureIds(args, 1);
}

// captures 3 frames
void CaptureIds3(const FunctionCallbackInfo<Value>& args) {
    CaptureIds(args, 3);
}

void Last(const FunctionCallbackInfo<Value>& args) {
    args.GetReturnValue().Set(
        String::NewFromUtf8(args.GetIsolate(), g_last).ToLocalChecked());
}

NODE_MODULE_INIT() {
    NODE_SET_METHOD(exports, "bare", Bare);
    NODE_SET_METHOD(exports, "capture", CaptureStr3);
    NODE_SET_METHOD(exports, "captureIds1", CaptureIds1);
    NODE_SET_METHOD(exports, "captureIds3", CaptureIds3);
    NODE_SET_METHOD(exports, "last", Last);
}