#!/usr/bin/env bash
exec curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:8074/api/rapo/portfolios
