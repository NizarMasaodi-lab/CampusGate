#!/bin/bash
cd "$(dirname "$0")"
echo "نظام المطابقة الذكي V12 - جاهز Offline"
echo "افتح: http://127.0.0.1:5000/"
echo "الدخول: نزار المسعودي / 777879888"
(xdg-open http://127.0.0.1:5000/ 2>/dev/null || open http://127.0.0.1:5000/ 2>/dev/null || true) &
./venv/bin/python web_app.py
