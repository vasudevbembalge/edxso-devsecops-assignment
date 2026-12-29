import os, hmac


def token(i):
    return hmac.digest(os.environ["SECRET"].encode(), str(i).encode(), "sha256").hex()


if __name__ == "__main__":
    for i in [1, 2, "ops"]:
        print(i, token(i))
