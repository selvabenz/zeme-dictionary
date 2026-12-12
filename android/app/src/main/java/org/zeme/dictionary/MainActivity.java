package org.zeme.dictionary;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Bundle;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.View;
import android.view.ViewGroup;
import android.widget.*;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.*;

/** Offline review edition: no network, analytics, accounts or Android permissions. */
public class MainActivity extends Activity {
    private final List<JSONObject> entries = new ArrayList<>();
    private final List<JSONObject> visible = new ArrayList<>();
    private JSONObject bible = new JSONObject();
    private JSONObject metadata = new JSONObject();
    private SharedPreferences prefs;
    private Set<String> favourites;
    private ArrayAdapter<String> adapter;
    private EditText search;
    private TextView summary;
    private CheckBox savedOnly;
    private boolean ready = false;
    private static final int INK = Color.rgb(23, 61, 54);

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("dictionary", MODE_PRIVATE);
        favourites = new HashSet<>(prefs.getStringSet("saved", Collections.emptySet()));
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(20), dp(20), dp(20), 0);
        root.setBackgroundColor(Color.rgb(248, 247, 241));
        TextView title = text("Zeme Dictionary", 28);
        title.setTextColor(INK);
        root.addView(title);
        root.addView(text("Zeme · English · हिन्दी", 16));
        TextView draft = text("REVIEW EDITION · Meanings pending community review", 14);
        draft.setPadding(0, dp(14), 0, dp(12));
        root.addView(draft);
        search = new EditText(this);
        search.setSingleLine(true);
        search.setHint("Search Zeme, English or हिन्दी");
        search.setContentDescription("Search dictionary");
        search.setEnabled(false);
        root.addView(search, new LinearLayout.LayoutParams(-1, -2));
        savedOnly = new CheckBox(this);
        savedOnly.setText("Saved words");
        root.addView(savedOnly);
        summary = text("Loading offline dictionary…", 14);
        root.addView(summary);
        ListView list = new ListView(this);
        adapter = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1, new ArrayList<>());
        list.setAdapter(adapter);
        root.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));
        Button about = new Button(this);
        about.setText("About this community review edition");
        root.addView(about);
        setContentView(root);
        // Insets keep controls away from system bars on modern Android versions.
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(dp(20) + insets.getSystemWindowInsetLeft(), dp(12) + insets.getSystemWindowInsetTop(),
                dp(20) + insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets;
        });
        root.requestApplyInsets();
        list.setOnItemClickListener((parent, view, position, id) -> showEntry(visible.get(position)));
        savedOnly.setOnCheckedChangeListener((button, checked) -> filter());
        search.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) { filter(); }
            public void afterTextChanged(Editable value) {}
        });
        about.setOnClickListener(v -> new AlertDialog.Builder(this).setTitle("About Zeme Dictionary")
            .setMessage(metadata.optString("notice", "Loading…") + "\n\n" + metadata.optString("credits")
                + "\n\nBible spelling is preserved in examples. Search combines case and apostrophe variants; ü remains distinct from u."
                + "\n\nWorks offline. Saved words stay on this device. No usage data is collected."
                + "\n\nThis preview contains word forms, including names and inflections. It is not a reviewed trilingual dictionary.")
            .setPositiveButton("Close", null).show());
        new Thread(() -> {
            try (InputStream input = getAssets().open("dictionary.json");
                 ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                byte[] buffer = new byte[8192];
                int count;
                while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                JSONObject data = new JSONObject(output.toString(StandardCharsets.UTF_8.name()));
                JSONArray array = data.getJSONArray("entries");
                List<JSONObject> loaded = new ArrayList<>();
                for (int i = 0; i < array.length(); i++) loaded.add(array.getJSONObject(i));
                runOnUiThread(() -> {
                    metadata = data;
                    if ("reviewed".equals(data.optString("stage"))) {
                        draft.setText("COMMUNITY DICTIONARY · Reviewed entries");
                    }
                    bible = data.optJSONObject("verses");
                    entries.addAll(loaded);
                    ready = true;
                    search.setEnabled(true);
                    filter();
                });
            } catch (Exception error) {
                runOnUiThread(() -> summary.setText("Dictionary could not load. Please reinstall the app."));
            }
        }, "dictionary-loader").start();
    }

    private static String key(String value) {
        return Normalizer.normalize(value, Normalizer.Form.NFC).toLowerCase(Locale.ROOT)
            .replace('’', '\'').replace('ʻ', '\'');
    }

    private void filter() {
        if (!ready) return;
        String query = key(search.getText().toString().trim());
        visible.clear();
        List<String> labels = new ArrayList<>();
        int matches = 0;
        for (JSONObject entry : entries) {
            if (savedOnly.isChecked() && !favourites.contains(entry.optString("id"))) continue;
            JSONObject definitions = entry.optJSONObject("definitions");
            String meanings = definitions == null ? "" : definitions.optString("en") + " " + definitions.optString("hi");
            if (!key(entry.optString("headword") + " " + meanings).contains(query)) continue;
            matches++;
            if (visible.size() < 200) {
                visible.add(entry);
                labels.add((favourites.contains(entry.optString("id")) ? "★ " : "") + entry.optString("headword"));
            }
        }
        adapter.clear();
        adapter.addAll(labels);
        summary.setText(matches == 0 ? "No matching words. Try another spelling."
            : matches + " words" + (matches > 200 ? " · Showing first 200; type to narrow results" : ""));
    }

    private void showEntry(JSONObject entry) {
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(22), dp(8), dp(22), dp(16));
        boolean approved = "approved".equals(entry.optString("status"));
        content.addView(text(approved ? "Reviewed entry" : "Candidate word form · not yet reviewed", 14));
        JSONObject definitions = entry.optJSONObject("definitions");
        String en = definitions == null ? "" : definitions.optString("en");
        String hi = definitions == null ? "" : definitions.optString("hi");
        content.addView(text("English\n" + (en.isEmpty() ? "Meaning awaiting review" : en), 18));
        content.addView(text("हिन्दी\n" + (hi.isEmpty() ? "अर्थ की समीक्षा बाकी है" : hi), 18));
        content.addView(text("Bible occurrences: " + entry.optInt("frequency", 0), 14));
        JSONArray refs = entry.optJSONArray("references");
        if (refs != null) for (int i = 0; i < refs.length(); i++) {
            String ref = refs.optString(i);
            content.addView(text(ref, 16));
            TextView example = text(bible == null ? "" : bible.optString(ref), 18);
            example.setTextIsSelectable(true);
            content.addView(example);
        }
        ScrollView scroll = new ScrollView(this);
        scroll.addView(content);
        String id = entry.optString("id");
        new AlertDialog.Builder(this).setTitle(entry.optString("headword")).setView(scroll)
            .setPositiveButton("Close", null)
            .setNeutralButton(favourites.contains(id) ? "Unsave word" : "Save word", (dialog, which) -> {
                if (!favourites.add(id)) favourites.remove(id);
                prefs.edit().putStringSet("saved", new HashSet<>(favourites)).apply();
                filter();
            }).show();
    }

    private TextView text(String value, int size) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(INK);
        view.setPadding(0, dp(5), 0, dp(8));
        return view;
    }
    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }
}
