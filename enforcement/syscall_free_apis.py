"""Registry of APIs verified not to directly invoke system calls for the target Node.js version."""


SYSCALL_FREE_APIS = frozenset({
    "path.join",
})

def is_syscall_free(api: str) -> bool:
    return api in SYSCALL_FREE_APIS

