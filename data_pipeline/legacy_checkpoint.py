"""Read only the model weights from a legacy-format torch checkpoint.

The ESM1b checkpoint is stored in torch's pre-zipfile format, which
cannot be memory-mapped, and it holds optimiser state as well as the
weights (about 7.8 GB in all for a model of about 2.6 GB). Loading it
whole needs more memory than a small machine has. This module reads the
same layout that ``torch.serialization._legacy_load`` reads, but keeps
only the tensors of one top-level entry (``"model"`` by default) and
seeks past every other storage.

Layout (checked against ``torch/serialization.py``, ``_legacy_load``):
three pickles (magic number, protocol version, system info), the main
pickle whose persistent ids point at storages, a pickle with the sorted
list of storage keys, then, in key order, each storage as an 8-byte
little-endian element count followed by the raw elements.

The reader refuses to continue if its assumptions fail: each stored
element count must equal the one in the persistent id, and the end of
the last storage must be the end of the file.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# pickle reads the checkpoint; struct decodes the element counts.
import pickle
import struct

# Path handles file locations independently of the operating system.
from pathlib import Path

# Storage type name -> (dtype name, bytes per element).
DTYPE_BY_STORAGE = {
    "FloatStorage": ("float32", 4), "DoubleStorage": ("float64", 8),
    "HalfStorage": ("float16", 2), "BFloat16Storage": ("bfloat16", 2),
    "LongStorage": ("int64", 8), "IntStorage": ("int32", 4),
    "ShortStorage": ("int16", 2), "CharStorage": ("int8", 1),
    "ByteStorage": ("uint8", 1), "BoolStorage": ("bool", 1),
}


class StorageRef:
    """A storage in the file, possibly a view of a larger root."""

    def __init__(self, key, dtype_name, element_size, root_numel,
                 view_offset, view_numel):
        """Store where the storage is and how it is laid out."""
        # Key of the root storage in the file.
        self.key = key
        # Element type and its size in bytes.
        self.dtype_name = dtype_name
        self.element_size = element_size
        # Elements in the root storage, and the view's offset and size.
        self.root_numel = root_numel
        self.view_offset = view_offset
        self.view_numel = view_numel


class TensorRef:
    """A tensor as a storage, an offset, a size and strides."""

    def __init__(self, storage, offset, size, stride):
        """Store the description; no data is read."""
        # The storage the tensor lives in.
        self.storage = storage
        # Offset, shape and strides.
        self.offset = offset
        self.size = tuple(size)
        self.stride = tuple(stride)


class Stub:
    """Stand-in for a class that cannot be imported."""

    def __init__(self, *args, **kwargs):
        """Keep the constructor arguments."""
        # Remember what the original class was built with.
        self.args, self.kwargs = args, kwargs

    def __setstate__(self, state):
        """Keep the pickled state."""
        # Remember the pickled attributes.
        self.state = state


def _rebuild_tensor(storage, offset, size, stride, *rest):
    """Describe a tensor instead of building it."""
    # A placeholder that records the layout.
    return TensorRef(storage, offset, size, stride)


def _rebuild_parameter(data, *rest):
    """Return the parameter's data unchanged."""
    # A parameter is its tensor placeholder here.
    return data


class _Unpickler(pickle.Unpickler):
    """Unpickler that records storages and tensors, not data."""

    def __init__(self, *args, **kwargs):
        """Create the unpickler with an empty storage table."""
        # Initialise the standard unpickler.
        super().__init__(*args, **kwargs)
        # Root key -> StorageRef (element count).
        self.storages: dict = {}

    def find_class(self, module, name):
        """Map torch classes to placeholders; stub unknown classes."""
        # Tensor builders become placeholders.
        if module == "torch._utils" and name in ("_rebuild_tensor_v2",
                                                  "_rebuild_tensor"):
            return _rebuild_tensor
        if module == "torch._utils" and name == "_rebuild_parameter":
            return _rebuild_parameter
        # Any other torch._utils function is not supported.
        if module == "torch._utils":
            raise pickle.UnpicklingError(
                f"unsupported torch._utils function {name}")
        # The storage type is only needed by name.
        if module == "torch" and name in DTYPE_BY_STORAGE:
            return name
        try:
            return super().find_class(module, name)
        except (ImportError, AttributeError):
            # A class that cannot be imported is replaced by a stub.
            return Stub

    def persistent_load(self, saved_id):
        """Return a placeholder for the storage in ``saved_id``."""
        # Only storage ids are expected.
        if saved_id[0] != "storage":
            raise pickle.UnpicklingError(
                f"unknown persistent id {saved_id[0]}")
        # Unpack the id: type, key, location, size and optional view.
        storage_type, root_key, _location, numel, view = saved_id[1:]
        name = storage_type if isinstance(storage_type, str) else \
            storage_type.__name__
        dtype_name, element_size = DTYPE_BY_STORAGE[name]
        if view is None:
            # The whole root storage.
            ref = StorageRef(root_key, dtype_name, element_size, numel,
                             0, numel)
        else:
            # A view into the root storage.
            _view_key, offset, view_numel = view
            ref = StorageRef(root_key, dtype_name, element_size, numel,
                             offset, view_numel)
        # Remember the first reference to each root storage.
        self.storages.setdefault(root_key, ref)
        return ref


def load_entry(path: Path, entry: str = "model") -> tuple[dict, dict]:
    """Return (tensors of ``entry``, the other top-level items as read).

    Tensors in the other items stay as ``TensorRef`` placeholders and no
    data is read for them.
    """
    # torch is imported here, so importing this module needs no torch.
    import torch
    from torch.serialization import MAGIC_NUMBER, PROTOCOL_VERSION

    # Accept a string as well as a Path.
    path = Path(path)
    with path.open("rb") as handle:
        # The first two pickles identify the format.
        if pickle.load(handle) != MAGIC_NUMBER:
            raise RuntimeError("not a legacy torch checkpoint (magic number)")
        if pickle.load(handle) != PROTOCOL_VERSION:
            raise RuntimeError("unexpected legacy protocol version")
        # System info, then the main pickle and the storage keys.
        pickle.load(handle)
        unpickler = _Unpickler(handle)
        result = unpickler.load()
        keys = pickle.load(handle)
        data_start = handle.tell()

        # Offsets of every storage, from the element counts in the main
        # pickle.
        position = data_start
        offsets = {}
        for key in keys:
            ref = unpickler.storages[key]
            offsets[key] = position
            position += 8 + ref.root_numel * ref.element_size
        # The storages must end exactly at the end of the file.
        file_size = path.stat().st_size
        if position != file_size:
            raise RuntimeError(
                f"layout check failed: storages end at {position}, "
                f"file is {file_size} bytes")

        # Root tensors already read, by storage key.
        cache: dict = {}

        def root_tensor(ref: StorageRef):
            """Read a root storage from the file once."""
            if ref.key not in cache:
                # Seek to the storage and check its element count.
                handle.seek(offsets[ref.key])
                (count,) = struct.unpack("<q", handle.read(8))
                if count != ref.root_numel:
                    raise RuntimeError(
                        f"storage {ref.key}: file has {count} elements, "
                        f"pickle says {ref.root_numel}")
                # Read the raw elements as a tensor.
                raw = bytearray(handle.read(count * ref.element_size))
                dtype = getattr(torch, ref.dtype_name)
                cache[ref.key] = torch.frombuffer(raw, dtype=dtype)
            return cache[ref.key]

        def build(tensor: TensorRef):
            """Build a tensor as a strided view of its root storage."""
            # The root tensor, read once.
            base = root_tensor(tensor.storage)
            # Cut the tensor out of it with its own layout.
            return base.as_strided(tensor.size, tensor.stride,
                                   tensor.storage.view_offset + tensor.offset)

        def convert(obj):
            """Replace placeholders by tensors, recursing into dicts."""
            # A placeholder becomes a real tensor.
            if isinstance(obj, TensorRef):
                return build(obj)
            # Dictionaries are converted value by value.
            if isinstance(obj, dict):
                return type(obj)((k, convert(v)) for k, v in obj.items())
            # Anything else stays as it is.
            return obj

        # Only the requested entry is converted to real tensors.
        tensors = convert(result[entry])
    # Everything else keeps its placeholders.
    others = {k: v for k, v in result.items() if k != entry}
    return tensors, others
