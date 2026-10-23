# C11: disabled persistence release guard

Status: runtime disk-cache guard implemented; persistence activation deferred.

The PS5 physical-device patch keeps both Mesa disk-cache pointers null before
device initialization can create a cache, independently of environment variables
or a preserved client platform object. This does not change the Vulkan pipeline
cache API or live in-memory pipeline reuse. Null cache handling already exists
through Mesa's cache helpers. The original PC path remains unchanged.

Serialized pipeline-cache files are owned by the client; the shared driver
cannot prove that a client never saves a valid API blob. `cache_policy.py`
therefore requires an explicit relink declaration rejecting serialized reads and
writes as well as disk persistence. Two host methods check the valid declaration
and reject all three enable paths and missing metadata, normally and under
`python -O`. Client source review and eventual native tests remain required.

No cache writer or new compiler thread pool is added. Existing Mesa compilation
machinery remains intact. C10's identity enables future separate qualification;
it does not grant permission to enable persistence now. The original archive and
disabled client cache policy remain rollback. No startup acceleration is claimed.
