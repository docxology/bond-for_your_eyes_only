"""ATAC targeting-communicator escrow/recovery protocol.

The ATAC (Automatic Targeting Attack Communicator) is the mission's lost-key
device. Its cryptographic key must never sit in one place: it is *escrowed* —
split into shares held by separate custodians such that no single custodian
can release it, and the device can be recovered only when a quorum agrees.

This module implements a deterministic key-escrow and recovery protocol built
on real mathematics:

* **Shamir secret sharing** over a prime field ``GF(p)`` — the ATAC key is a
  field element ``s``; we sample a random polynomial of degree ``k-1`` with
  constant term ``s`` and hand each custodian one point ``(x_i, y_i)``. Any
  ``k`` of the ``n`` points reconstruct ``s`` by Lagrange interpolation, while
  fewer than ``k`` points give no information about the key.
* **Share commitment** — each share is committed as ``g^{H(x_i, y_i)} mod p``
  (where ``g`` is a primitive root and ``H`` is a domain-separated SHA-256
  digest) so any party can *verify* a share was not tampered with during
  custody without needing the secret.
* **Custody chain** — a hash-chained ledger of handoffs. Each transfer records
  ``(index, from, to, prev_hash)`` and the whole chain is bound together via
  SHA-256, so custody is auditable and append-only.
* **Release** — recovery reconstructs the key from a verified quorum of
  shares and confirms it reproduces the escrowed key fingerprint.

Everything is deterministic: the RNG is fixed-seed, the field is fixed, and no
wall-clock time appears in any persisted artifact.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Sequence
from dataclasses import dataclass, field

__all__ = [
    "KEY_BOUND",
    "PRIME",
    "PRIMITIVE_ROOT",
    "CustodyTransfer",
    "EscrowError",
    "EscrowState",
    "commit_share",
    "create_escrow",
    "custody_chain_for",
    "custody_chain_hash",
    "custody_chain_is_consistent",
    "generate_custody_transfer",
    "is_primitive_root",
    "key_fingerprint",
    "mod_inverse",
    "recover_key",
    "release_key",
    "split_key",
    "verify_share",
]

#: A 61-bit Mersenne prime; large enough for our key space and convenient for
#: deterministic modular arithmetic. Fixed so outputs are reproducible.
PRIME = 2**61 - 1
#: A verified primitive root modulo ``PRIME`` (order ``PRIME - 1``). The
#: multiplicative order is checked by :func:`is_primitive_root` in the tests.
PRIMITIVE_ROOT = 37

#: Exclusive upper bound for a synthesised ATAC key. It covers the whole
#: multiplicative field ``[1, PRIME)`` so the key space is not confined to a
#: small brute-forceable range.
KEY_BOUND = PRIME

#: Domain separator for share commitments, so a digest cannot be replayed
#: across protocols or share formats.
COMMITMENT_DOMAIN = "atac-share-commitment-v1"
#: Domain separator for the key fingerprint used to confirm a release.
FINGERPRINT_DOMAIN = "atac-key-fingerprint-v1"


class EscrowError(ValueError):
    """Raised for invalid escrow operations (bad quorum, tampered share)."""


@dataclass(frozen=True)
class CustodyTransfer:
    """A single auditable handoff of a share within the custody chain.

    ``index`` is a deterministic monotonic sequence number (position in the
    chain), ``prev_hash`` links the transfer to the one before it, and
    ``chain_hash`` is the commitment binding this record.
    """

    index: int
    from_holder: str
    to_holder: str
    prev_hash: str = ""
    chain_hash: str = ""

    def __post_init__(self) -> None:
        if self.index < 0:
            raise ValueError("CustodyTransfer.index must be >= 0")


@dataclass(frozen=True)
class EscrowState:
    """The full escrow: key fingerprint, quorum, shares, commitments, chain.

    All fields are immutable after creation. The shares themselves are held
    by the escrow for simulation/recovery; ``commitments`` let any party
    verify a share without revealing it.
    """

    key_fingerprint: str
    threshold: int
    num_shares: int
    prime: int
    shares: tuple[tuple[int, int], ...]
    commitments: tuple[int, ...]
    custodian_labels: tuple[str, ...]
    custody_chain: tuple[CustodyTransfer, ...] = field(default_factory=tuple)
    commitment_generator: int = PRIMITIVE_ROOT

    def __post_init__(self) -> None:
        if self.threshold < 2:
            raise ValueError(
                "EscrowState.threshold must be >= 2 (a single custodian cannot be a quorum)"
            )
        if not (self.threshold <= self.num_shares <= len(self.shares)):
            raise ValueError(
                "EscrowState.threshold/num_shares inconsistent with shares"
            )
        if not (self.threshold <= len(self.commitments)):
            raise ValueError(
                "EscrowState.commitments must cover at least threshold shares"
            )


# --------------------------------------------------------------------------- #
# Modular arithmetic
# --------------------------------------------------------------------------- #


def _egcd(a: int, b: int) -> tuple[int, int, int]:
    if b == 0:
        return (a, 1, 0)
    g, x1, y1 = _egcd(b, a % b)
    return (g, y1, x1 - (a // b) * y1)


def mod_inverse(a: int, p: int) -> int:
    """Return the modular inverse of ``a`` modulo prime ``p`` (extended Euclid).

    Raises :class:`EscrowError` when ``a`` is not invertible (``a % p == 0``).
    """
    a = a % p
    if a == 0:
        raise EscrowError("modular inverse of 0 is undefined")
    g, x, _ = _egcd(a, p)
    if g != 1:
        raise EscrowError(f"{a} is not invertible modulo {p}")
    return x % p


def _mod_pow(base: int, exp: int, p: int) -> int:
    return pow(base, exp, p)


def _prime_factors(n: int) -> tuple[int, ...]:
    """Return the distinct prime factors of ``n``."""
    factors: list[int] = []
    divisor = 2
    while divisor * divisor <= n:
        if n % divisor == 0:
            factors.append(divisor)
            while n % divisor == 0:
                n //= divisor
        divisor += 1
    if n > 1:
        factors.append(n)
    return tuple(factors)


def is_primitive_root(g: int, p: int = PRIME) -> bool:
    """Return whether ``g`` generates the multiplicative group modulo ``p``.

    A generator has order ``p - 1`` exactly when ``g^((p-1)/q) != 1`` for
    every distinct prime factor ``q`` of ``p - 1``.
    """
    if p < 3 or g <= 0 or g % p == 0:
        return False
    return all(pow(g, (p - 1) // q, p) != 1 for q in _prime_factors(p - 1))


def _primitive_root_for(prime: int) -> int:
    """Return a verified primitive root modulo ``prime``.

    :data:`PRIMITIVE_ROOT` is only a generator of the default production field;
    a custom modulus gets the smallest generator found by :func:`is_primitive_root`.
    """
    if prime == PRIME:
        return PRIMITIVE_ROOT
    for candidate in range(2, prime):
        if is_primitive_root(candidate, prime):
            return candidate
    raise EscrowError(f"no primitive root found modulo {prime}")


def key_fingerprint(key: int) -> str:
    """Return the domain-separated SHA-256 fingerprint binding ``key``.

    The fingerprint is used internally to confirm a released key against the
    escrow. It is deliberately not published in the mission brief: an
    unsalted digest of a small key space would be an offline verifier.
    """
    payload = f"{FINGERPRINT_DOMAIN}|{key}".encode()
    return hashlib.sha256(payload).hexdigest()


def _lagrange_interpolate(points: Sequence[tuple[int, int]], x: int, p: int) -> int:
    """Evaluate the interpolation polynomial at ``x`` over ``GF(p)``.

    ``points`` are ``(x_i, y_i)`` shares; with ``k`` distinct points this
    reconstructs the unique degree ``k-1`` polynomial, and at ``x = 0``
    returns the constant term — the escrowed key.
    """
    result = 0
    n = len(points)
    for i in range(n):
        xi, yi = points[i]
        num = 1 % p
        den = 1 % p
        for j in range(n):
            if i == j:
                continue
            xj, _ = points[j]
            num = (num * (x - xj)) % p
            den = (den * (xi - xj)) % p
        term = (yi * num % p) * mod_inverse(den, p) % p
        result = (result + term) % p
    return result


# --------------------------------------------------------------------------- #
# Key / share generation
# --------------------------------------------------------------------------- #


def split_key(
    key: int,
    threshold: int,
    num_shares: int,
    *,
    prime: int = PRIME,
    seed: int = 0,
) -> tuple[tuple[int, int], ...]:
    """Deterministically split ``key`` into ``num_shares`` using Shamir's scheme.

    Args:
        key: The secret (a positive field element < ``prime``).
        threshold: Number of shares required to reconstruct (``k``).
        num_shares: Total number of shares to emit (``n >= k``).
        prime: The field modulus (default :data:`PRIME`).
        seed: Fixed RNG seed (deterministic).

    Returns:
        ``num_shares`` points ``(x, y)`` over ``GF(prime)``.

    Raises:
        EscrowError: if inputs are inconsistent.
    """
    if not (0 < key < prime):
        raise EscrowError(f"key must be in (0, {prime})")
    if not (2 <= threshold <= num_shares):
        raise EscrowError(
            f"need 2 <= threshold({threshold}) <= num_shares({num_shares})"
        )
    if num_shares >= prime:
        raise EscrowError(
            f"num_shares({num_shares}) must be < prime({prime}): "
            "only prime - 1 distinct nonzero evaluation points exist"
        )
    rng = random.Random(seed)
    # polynomial coefficients: a_0 = key, a_1..a_{k-1} random in GF(p)
    coeffs = [key % prime] + [rng.randrange(1, prime) for _ in range(threshold - 1)]
    shares: list[tuple[int, int]] = []
    used_x: set[int] = set()
    while len(shares) < num_shares:
        x = rng.randrange(1, prime)
        if x in used_x:
            continue
        used_x.add(x)
        y = 0
        for power, coeff in enumerate(coeffs):
            y = (y + coeff * _mod_pow(x, power, prime)) % prime
        shares.append((x, y))
    return tuple(shares)


def commit_share(
    share: tuple[int, int], *, prime: int = PRIME, g: int = PRIMITIVE_ROOT
) -> int:
    """Return a public commitment binding the full share ``(x, y)``.

    The commitment is ``g^{H(x, y)} mod p`` where ``H`` is a domain-separated
    SHA-256 digest reduced modulo ``p - 1``. Binding both coordinates means
    neither ``x`` nor ``y`` can be altered without invalidating the
    commitment, and a primitive-root generator ``g`` gives the exponent map
    full order. ``g`` is validated with :func:`is_primitive_root` for the
    supplied ``prime``; a custom modulus therefore needs its own generator
    (``create_escrow`` picks one automatically).
    """
    if not is_primitive_root(g, prime):
        raise EscrowError(f"generator {g} is not a primitive root modulo {prime}")
    x, y = share
    digest = hashlib.sha256(f"{COMMITMENT_DOMAIN}|{x}|{y}".encode()).digest()
    exponent = int.from_bytes(digest, "big") % (prime - 1)
    return _mod_pow(g, exponent, prime)


def verify_share(
    share: tuple[int, int],
    commitment: int,
    *,
    prime: int = PRIME,
    g: int = PRIMITIVE_ROOT,
) -> bool:
    """Return True when the commitment binds this exact share ``(x, y)``."""
    return commit_share(share, prime=prime, g=g) == commitment


def recover_key(
    shares: Sequence[tuple[int, int]],
    *,
    prime: int = PRIME,
) -> int:
    """Reconstruct the escrowed key from a quorum of shares (Lagrange at 0)."""
    if len(shares) < 2:
        raise EscrowError("need at least 2 shares to reconstruct the key")
    return _lagrange_interpolate(shares, 0, prime)


# --------------------------------------------------------------------------- #
# Custody chain
# --------------------------------------------------------------------------- #


def custody_chain_hash(
    prev_hash: str, index: int, from_holder: str, to_holder: str
) -> str:
    """Return the SHA-256 chain commitment for a custody transfer."""
    payload = f"{prev_hash}|{index}|{from_holder}|{to_holder}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def generate_custody_transfer(
    index: int,
    from_holder: str,
    to_holder: str,
    prev_hash: str,
) -> CustodyTransfer:
    """Build a custody transfer with its own committed chain hash."""
    chain_hash = custody_chain_hash(prev_hash, index, from_holder, to_holder)
    return CustodyTransfer(
        index=index,
        from_holder=from_holder,
        to_holder=to_holder,
        prev_hash=prev_hash,
        chain_hash=chain_hash,
    )


def custody_chain_for(holders: Sequence[str]) -> tuple[CustodyTransfer, ...]:
    """Build a deterministic SHA-256 hash-chained custody ledger over ``holders``.

    The first transfer is the genesis record (``from_holder == ""``), and every
    subsequent transfer chains to the previous one via its ``chain_hash``, so
    the ledger is append-only: a handoff cannot be inserted, removed, or edited
    without breaking every later link. Returns an empty tuple for an empty
    ``holders`` sequence.
    """
    chain: list[CustodyTransfer] = []
    prev_hash = ""
    for index, holder in enumerate(holders):
        from_holder = "" if index == 0 else holders[index - 1]
        transfer = generate_custody_transfer(index, from_holder, holder, prev_hash)
        chain.append(transfer)
        prev_hash = transfer.chain_hash
    return tuple(chain)


def custody_chain_is_consistent(chain: Sequence[CustodyTransfer]) -> bool:
    """Return whether ``chain`` is a well-formed linked custody ledger.

    Every transfer must be a consecutive index starting at 0, carry a non-empty
    ``chain_hash`` that recomputes from its own ``(prev_hash, index,
    from_holder, to_holder)``, and chain to the record before it. This is the
    derivable property a custody-audit verdict checks.
    """
    prev_hash = ""
    for index, transfer in enumerate(chain):
        if transfer.index != index:
            return False
        if transfer.prev_hash != prev_hash:
            return False
        if transfer.chain_hash != custody_chain_hash(
            transfer.prev_hash, transfer.index, transfer.from_holder, transfer.to_holder
        ):
            return False
        prev_hash = transfer.chain_hash
    return True


# --------------------------------------------------------------------------- #
# High-level escrow
# --------------------------------------------------------------------------- #


def create_escrow(
    key: int,
    *,
    threshold: int,
    num_shares: int,
    custodian_labels: Sequence[str],
    seed: int = 0,
    prime: int = PRIME,
    custody_chain: Sequence[CustodyTransfer] = (),
) -> EscrowState:
    """Create a deterministic escrow for ``key`` under a quorum rule.

    Args:
        key: The ATAC key to escrow.
        threshold: Quorum size required to release the key.
        num_shares: Total shares to distribute among custodians.
        custodian_labels: Named custodians (``num_shares`` of them).
        seed: Fixed RNG seed.
        prime: Field modulus.
        custody_chain: The SHA-256 hash-chained handoff ledger the escrow
            carries (see :func:`custody_chain_for`); empty by default.

    Returns:
        An :class:`EscrowState` binding fingerprint, shares, commitments, and
        the custody chain.
    """
    if len(custodian_labels) != num_shares:
        raise EscrowError(
            f"need {num_shares} custodian labels, got {len(custodian_labels)}"
        )
    shares = split_key(key, threshold, num_shares, prime=prime, seed=seed)
    generator = _primitive_root_for(prime)
    commitments = tuple(
        commit_share(share, prime=prime, g=generator) for share in shares
    )
    fingerprint = key_fingerprint(key)
    return EscrowState(
        key_fingerprint=fingerprint,
        threshold=threshold,
        num_shares=num_shares,
        prime=prime,
        shares=shares,
        commitments=commitments,
        custodian_labels=tuple(custodian_labels),
        custody_chain=tuple(custody_chain),
        commitment_generator=generator,
    )


def release_key(
    escrow: EscrowState,
    share_indices: Sequence[int],
    *,
    verify: bool = True,
) -> int:
    """Recover the escrowed key from a quorum of authenticated shares.

    Args:
        escrow: The escrow holding the shares and commitments.
        share_indices: Positions (into ``escrow.shares``) forming the quorum.
        verify: When True (default), every share is checked against its
            commitment first; a failed check raises :class:`EscrowError`.

    Returns:
        The reconstructed key, confirmed to match the escrow fingerprint.
    """
    if len(share_indices) < escrow.threshold:
        raise EscrowError(
            f"release needs a quorum of {escrow.threshold} shares, got {len(share_indices)}"
        )
    chosen: list[tuple[int, int]] = []
    for idx in share_indices:
        if not (0 <= idx < len(escrow.shares)):
            raise EscrowError(f"share index {idx} out of range")
        share = escrow.shares[idx]
        if verify and not verify_share(
            share,
            escrow.commitments[idx],
            prime=escrow.prime,
            g=escrow.commitment_generator,
        ):
            raise EscrowError(f"share {idx} failed verification (tampered in custody)")
        chosen.append(share)
    key = recover_key(chosen, prime=escrow.prime)
    if key_fingerprint(key) != escrow.key_fingerprint:
        raise EscrowError("reconstructed key does not match the escrowed fingerprint")
    return key
