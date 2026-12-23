package dev.glidecue;

import android.accessibilityservice.*;
import android.app.AlertDialog;
import android.graphics.*;
import android.hardware.HardwareBuffer;
import android.os.*;
import android.view.*;
import android.view.accessibility.*;
import android.widget.*;
import java.io.*;
import java.util.concurrent.*;
import java.util.regex.Pattern;
import org.json.*;

public final class AgentService extends AccessibilityService {
    static AgentService live;
    private final Handler main=new Handler(Looper.getMainLooper());
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private static final Pattern CAUTION=Pattern.compile(
        "send|delete|remove|pay|buy|transfer|submit|publish|post\\b|order|confirm|discard|erase|checkout|grant|allow|upload|share|replace|subscribe|enviar|eliminar|pagar|supprimer|envoyer|senden|löschen|发送|删除|支付|भेज|हटा",
        Pattern.CASE_INSENSITIVE);
    private int epoch,steps;
    private long deadline;
    private String goal,key,host,pinned;
    private Button stop;
    private AlertDialog prompt;
    private JSONArray history;
    private WindowManager wm;
    @Override protected void onServiceConnected(){
        live=this;
        wm=getSystemService(WindowManager.class);
    }
    @Override public void onAccessibilityEvent(AccessibilityEvent event){}
    @Override public void onInterrupt(){finishTask("Interrupted");}
    @Override public void onDestroy(){
        finishTask("Service disconnected"); live=null; worker.shutdownNow(); super.onDestroy();
    }
    private boolean log(String event,String detail){
        try(FileOutputStream out=openFileOutput("actions.jsonl",MODE_APPEND)){
            JSONObject row=new JSONObject().put("time_ms",System.currentTimeMillis()).put("step",steps).put("event",event).put("detail",detail);
            out.write((row.toString()+"\n").getBytes("UTF-8"));
            return true;
        }catch(Exception e){return false;}
    }
    void finishTask(String reason){
        if(stop==null)return;
        ++epoch;
        main.removeCallbacksAndMessages(null);
        if(prompt!=null){prompt.dismiss();prompt=null;}
        wm.removeView(stop);stop=null;
        log("finish",reason);
        goal=key=host=pinned=null;
        Toast.makeText(this,reason,Toast.LENGTH_LONG).show();
    }
    void begin(String request,String token,String service){
        finishTask("Replaced");
        int id=++epoch;
        goal=request; key=token;host=service;steps=0;history=new JSONArray();
        deadline=SystemClock.elapsedRealtime()+240000;
        stop=new Button(this);stop.setText("Stop • 6s");
        stop.setOnClickListener(v->finishTask("Emergency stop"));
        WindowManager.LayoutParams params=new WindowManager.LayoutParams(-2,-2,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,PixelFormat.TRANSLUCENT);
        params.gravity=Gravity.TOP|Gravity.END;
        wm.addView(stop,params);
        if(!log("start","User started task")){finishTask("Log unavailable");return;}
        main.postDelayed(()->{if(epoch==id)finishTask("Time limit");},240000);
        main.postDelayed(()->observe(id),6000);
    }
    private boolean active(int id){
        if(id!=epoch || stop==null)return false;
        if(SystemClock.elapsedRealtime()>=deadline){finishTask("Time limit");return false;}
        return true;
    }
    private AccessibilityNodeInfo root(){
        AccessibilityNodeInfo r=getRootInActiveWindow();
        if(r==null || r.getPackageName()==null)return null;
        String name=r.getPackageName().toString();
        if(name.equals(getPackageName()) || name.equals("android") || name.matches(".*(systemui|settings|permissioncontroller|packageinstaller|launcher|password|wallet|banking|termux).*"))return null;
        if(pinned==null)pinned=name;
        AccessibilityNodeInfo focus=r.findFocus(AccessibilityNodeInfo.FOCUS_INPUT);
        if(focus!=null && focus.isPassword())return null;
        return pinned.equals(name)?r:null;
    }
    private void observe(int id){
        if(!active(id))return;
        if(steps>=20){finishTask("Step limit");return;}
        AccessibilityNodeInfo r=root();
        if(r==null){finishTask("Open one safe app and stay in it");return;}
        int window=r.getWindowId();
        stop.setText("Stop • "+(++steps));
        if(!log("observe",pinned)){finishTask("Log unavailable");return;}
        takeScreenshot(Display.DEFAULT_DISPLAY,getMainExecutor(),new TakeScreenshotCallback(){
            @Override public void onFailure(int error){if(active(id))finishTask("Screen capture unavailable");}
            @Override public void onSuccess(ScreenshotResult result){
                try(HardwareBuffer buffer=result.getHardwareBuffer()){
                    if(!active(id))return;
                    AccessibilityNodeInfo current=root();
                    if(current==null || current.getWindowId()!=window){finishTask("App changed");return;}
                    Bitmap hardware=Bitmap.wrapHardwareBuffer(buffer,result.getColorSpace());
                    if(hardware==null){finishTask("Invalid screen");return;}
                    Bitmap frame=hardware.copy(Bitmap.Config.ARGB_8888,false);
                    int width=frame.getWidth(), height=frame.getHeight();
                    String instruction=goal,secret=key,origin=host;
                    JSONArray previous=history;
                    worker.execute(()->{
                        try {
                            JSONObject action=Brain.decide(AgentService.this,frame,instruction,secret,origin,previous);
                            main.post(()->review(id,window,width,height,action));
                        }catch(Exception e){main.post(()->{if(active(id))finishTask("Provider error. Check key or network.");});}
                        finally{frame.recycle();}
                    });
                }
            }
        });
    }
    private AccessibilityNodeInfo find(AccessibilityNodeInfo n,int x,int y,int depth){
        if(n==null || depth>32 || !n.isVisibleToUser())return null;
        Rect b=new Rect();n.getBoundsInScreen(b);
        if(!b.contains(x,y))return null;
        for(int i=n.getChildCount()-1;i>=0;i--){
            AccessibilityNodeInfo match=find(n.getChild(i),x,y,depth+1);
            if(match!=null)return match;
        }
        return n;
    }
    private AccessibilityNodeInfo target(AccessibilityNodeInfo r,String kind,int x,int y){
        if(kind.equals("type"))return r.findFocus(AccessibilityNodeInfo.FOCUS_INPUT);
        AccessibilityNodeInfo n=find(r,x,y,0);
        while(n!=null && !(kind.equals("click")?n.isClickable():n.isScrollable())){
            if(n.isPassword())return null;
            n=n.getParent();
        }
        return n;
    }
    private String label(AccessibilityNodeInfo node){
        if(node.isEditable()) return "editable field";
        String name=node.getContentDescription()==null?"":node.getContentDescription().toString();
        if(node.getText()!=null)name+=" "+node.getText();
        return name.trim();
    }
    private void review(int id,int window,int width,int height,JSONObject a){
        if(!active(id))return;
        try {
            if(a.length()!=7 || !(a.get("x") instanceof Integer) || !(a.get("y") instanceof Integer))throw new JSONException("schema");
            for(String field:new String[]{"kind","value","risk","reason","target"})
                if(!(a.get(field) instanceof String))throw new JSONException("type");
            int nx=a.getInt("x"),ny=a.getInt("y");
            String kind=a.getString("kind"),value=a.getString("value"),intent=a.getString("target"),reason=a.getString("reason"),risk=a.getString("risk");
            if(nx<0 || ny<0 || nx>1000 || ny>1000 || value.length()>300 || reason.length()>200 || intent.length()>200 ||
               !kind.matches("click|type|scroll up|scroll down|done|stop|wait") ||
               !risk.matches("routine|send|delete|pay|sensitive|uncertain") ||
               (kind.equals("type")?value.isEmpty():!value.isEmpty()) ||
               (value+intent+reason).matches("(?s).*[\\p{Cc}\\p{Cf}].*"))throw new JSONException("unsupported");
            JSONObject summary=new JSONObject().put("kind",kind).put("x",nx).put("y",ny).put("target",intent)
                .put("value",kind.equals("type")?"["+value.length()+" characters]":"");
            if(!log("decision",summary+" "+risk+" "+reason)){finishTask("Log unavailable");return;}
            if(kind.equals("done") || kind.equals("stop")){finishTask(kind+" • "+reason);return;}
            if(history.length()>=2 && history.get(history.length()-1).toString().equals(summary.toString()) &&
                history.get(history.length()-2).toString().equals(summary.toString())){finishTask("Repeated action");return;}
            if(history.length()>=8)history.remove(0);
            history.put(summary);
            if(kind.equals("wait")){main.postDelayed(()->observe(id),1200);return;}
            int x=Math.round(nx*(width-1)/1000f),y=Math.round(ny*(height-1)/1000f);
            AccessibilityNodeInfo r=root();
            if(r==null || r.getWindowId()!=window){finishTask("Window changed");return;}
            AccessibilityNodeInfo node=target(r,kind,x,y);
            if(node==null || !node.isEnabled() || node.isPassword() || (kind.equals("type") && !node.isEditable())){
                finishTask("Target unavailable or protected");return;
            }
            String name=label(node);
            Runnable dispatch=()->{
                if(!active(id))return;
                AccessibilityNodeInfo now=root();
                if(now==null || now.getWindowId()!=window || !node.refresh() || !node.equals(target(now,kind,x,y)) ||
                        !node.isEnabled() || node.isPassword() || !name.equals(label(node))){
                    finishTask("Target changed");return;
                }
                if(!log("dispatch",kind)){finishTask("Log unavailable");return;}
                boolean ok;
                if(kind.equals("type")){
                    Bundle args=new Bundle();
                    args.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,value);
                    ok=node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,args);
                }else ok=node.performAction(kind.equals("click")?AccessibilityNodeInfo.ACTION_CLICK:
                    kind.equals("scroll down")?AccessibilityNodeInfo.ACTION_SCROLL_FORWARD:AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD);
                if(!ok){finishTask("Action failed");return;}
                if(!log("executed",kind)){finishTask("Log unavailable");return;}
                main.postDelayed(()->observe(id),950);
            };
            if(!risk.equals("routine") || name.isEmpty() || CAUTION.matcher(name+" "+intent+" "+reason).find()
                || (kind.equals("type") && node.getText()!=null && node.getText().length()>0)){
                log("confirmation_requested",kind);
                prompt=new AlertDialog.Builder(this).setTitle("Approve once?")
                    .setMessage(kind+" • "+name+"\n"+intent+"\n"+reason+"\n"+value)
                    .setNegativeButton("Stop",(d,i)->finishTask("Declined"))
                    .setPositiveButton("Approve",(d,i)->{
                        if(active(id) && log("approved",kind)) main.postDelayed(dispatch,450);
                    }).setCancelable(false).create();
                prompt.getWindow().setType(WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY);
                prompt.show();
            }else dispatch.run();
        }catch(Exception e){finishTask("Invalid action or inaccessible control");}
    }
}
