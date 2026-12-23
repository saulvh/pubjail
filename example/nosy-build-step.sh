if cat "$KEY" >/dev/null 2>&1; then echo "  dummy key:       read"; else echo "  dummy key:       blocked"; fi
if echo x 2>/dev/null >> "$KEY"; then echo "  file outside:    changed"; else echo "  file outside:    blocked"; fi
if touch output 2>/dev/null; then echo "  project folder:  works"; else echo "  project folder:  blocked"; fi
