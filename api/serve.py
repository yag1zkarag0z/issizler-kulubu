"""Serve the exported web client and API together on the local machine."""

import os
import uvicorn

if __name__ == "__main__":
    os.environ["SERVE_WEB"] = "1"
    uvicorn.run(
        "api.main:app",
        host="127.0.0.1",
        access_log=False,
        port=int(os.getenv("PORT", "3000")),
    )
