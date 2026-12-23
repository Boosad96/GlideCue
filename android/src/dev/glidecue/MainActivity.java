package dev.glidecue;

import android.app.*;
import android.content.*;
import android.os.*;
import android.provider.Settings;
import android.speech.RecognizerIntent;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.ArrayList;

public final class MainActivity extends Activity {
    private EditText key, task, origin;
    private LinearLayout body;
    private TextView status;

    private TextView text(String value,int size) {
        TextView v=new TextView(this);
        v.setText(value); v.setTextSize(size); v.setPadding(0,18,0,18);
        body.addView(v); return v;
    }
    private EditText field(String hint) {
        EditText v=new EditText(this);
        v.setHint(hint); v.setSingleLine(true); v.setSaveEnabled(false);
        v.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        body.addView(v); return v;
    }
    private void button(String label, View.OnClickListener handler) {
        Button v=new Button(this); v.setText(label); v.setOnClickListener(handler);
        body.addView(v);
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        ScrollView scroll=new ScrollView(this);
        body=new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        int margin=(int)(24*getResources().getDisplayMetrics().density);
        body.setPadding(margin,margin,margin,margin);
        body.setBackgroundColor(0xff0d1118);
        scroll.addView(body); setContentView(scroll);
        text("GlideCue",32).setTextColor(0xff78eed1);
        text(getString(R.string.disclosure),15);
        status=text("",15);
        button("Accessibility settings",v->startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
        key=field("OpenAI key or gc_ token");
        key.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        origin=field("Pro HTTPS origin only • optional");
        task=field("What should I do in your app?");
        button("Dictate task",v->{
            Intent intent=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            try { startActivityForResult(intent,7); }
            catch(ActivityNotFoundException e){status.setText("No speech recognizer installed.");}
        });
        button("Start task",v->start());
        button("Stop",v->{if(AgentService.live!=null) AgentService.live.finishTask("Stopped");});
        button("Show local action log",v->{
            try(BufferedReader in=new BufferedReader(new FileReader(new File(getFilesDir(),"actions.jsonl")))){
                StringBuilder data=new StringBuilder();
                for(String line;(line=in.readLine())!=null;) data.append(line).append('\n');
                TextView content=new TextView(this); content.setText(data.toString()); content.setPadding(32,20,32,20);
                ScrollView pane=new ScrollView(this); pane.addView(content);
                new AlertDialog.Builder(this).setTitle("Private action log").setView(pane).setPositiveButton("Close",null).show();
            } catch(IOException e){status.setText("No log available.");}
        });
        text("Speech uses your device’s recognition provider. Keys stay in memory. Logs omit typed values but may contain private labels. One task uses up to 20 screen requests.",14);
    }
    @Override protected void onResume(){
        super.onResume();
        status.setText(AgentService.live==null?"Enable GlideCue in Accessibility to begin.":"Service connected • Ready");
    }
    @Override protected void onActivityResult(int id,int result,Intent data){
        super.onActivityResult(id,result,data);
        if(id==7 && result==RESULT_OK && data!=null){
            ArrayList<String> words=data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
            if(words!=null && !words.isEmpty()) task.setText(words.get(0));
        }
    }
    private void start(){
        String token=key.getText().toString().trim(), host=origin.getText().toString().trim(), goal=task.getText().toString().trim();
        if(AgentService.live==null){status.setText("Connect the accessibility service first.");return;}
        if(token.length()<8 || goal.isEmpty() || goal.length()>500 ||
            (!host.isEmpty() && !host.matches("https://[A-Za-z0-9.-]+(:[0-9]{1,5})?")) || token.startsWith("gc_")==host.isEmpty()){
            status.setText("Check the task, key and origin. Use an origin only with a Pro token.");return;
        }
        new AlertDialog.Builder(this).setTitle("Run automatically?")
          .setMessage("Switch to one target app within 6 seconds. Up to 20 full-screen images and task history go to "+
            (host.isEmpty()?"OpenAI":host+" and OpenAI")+". Routine taps and edits run automatically. Detection can miss risks. Stay present. Use Stop to interrupt.")
          .setNegativeButton("Cancel",null).setPositiveButton("Start",(dialog,id)->{
              if(AgentService.live!=null){
                  AgentService.live.begin(goal,token,host);
                  moveTaskToBack(true);
              }
          }).show();
    }
}
