package dev.glidecue;

import android.content.Context;
import android.graphics.Bitmap;
import android.util.Base64;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import javax.net.ssl.HttpsURLConnection;
import org.json.*;

final class Brain {
    private static String read(InputStream source) throws IOException {
        try(InputStream in=source; ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] bytes=new byte[4096];
            for(int n;(n=in.read(bytes))!=-1;){
                if(out.size()+n>512000) throw new IOException("Reply too large");
                out.write(bytes,0,n);
            }
            return out.toString("UTF-8");
        }
    }
    static JSONObject decide(Context ctx, Bitmap image, String goal, String token, String host, JSONArray history) throws Exception {
        JSONObject brain=new JSONObject(read(ctx.getAssets().open("brain.json")));
        float scale=Math.min(1f,1440f/Math.max(image.getWidth(),image.getHeight()));
        Bitmap small=Bitmap.createScaledBitmap(image,Math.round(image.getWidth()*scale),Math.round(image.getHeight()*scale),true);
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        small.compress(Bitmap.CompressFormat.PNG,100,out);
        if(small!=image) small.recycle();
        String encoded=Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP);
        JSONObject request=new JSONObject().put("goal",goal).put("platform","android").put("history",history);
        String endpoint=host+"/step";
        if(host.isEmpty()){
            endpoint="https://api.openai.com/v1/responses";
            JSONArray content=new JSONArray()
                .put(new JSONObject().put("type","input_text").put("text",request.toString()))
                .put(new JSONObject().put("type","input_image").put("image_url","data:image/png;base64,"+encoded));
            JSONObject format=new JSONObject().put("name","agent_step").put("strict",true)
                .put("type","json_schema").put("schema",brain.getJSONObject("schema"));
            request=new JSONObject().put("instructions",brain.getString("instructions")).put("model",brain.getString("model"))
                .put("store",false).put("max_output_tokens",850).put("text",new JSONObject().put("format",format))
                .put("input",new JSONArray().put(new JSONObject().put("role","user").put("content",content)));
        } else request.put("image",encoded);
        HttpsURLConnection conn=(HttpsURLConnection)new URL(endpoint).openConnection();
        try {
            conn.setInstanceFollowRedirects(false); conn.setConnectTimeout(10000);conn.setReadTimeout(35000);
            conn.setRequestMethod("POST");conn.setDoOutput(true);
            conn.setRequestProperty("Authorization","Bearer "+token);
            conn.setRequestProperty("Content-Type","application/json");
            try(OutputStream stream=conn.getOutputStream()){stream.write(request.toString().getBytes(StandardCharsets.UTF_8));}
            if(conn.getResponseCode()!=200) throw new IOException("Provider unavailable");
            JSONObject result=new JSONObject(read(conn.getInputStream()));
            if(!host.isEmpty())return result;
            if(!"completed".equals(result.getString("status"))) throw new IOException("Incomplete");
            JSONArray messages=result.getJSONArray("output");
            JSONObject action=null;
            for(int i=0;i<messages.length();i++){
                JSONObject m=messages.getJSONObject(i);
                if(!"message".equals(m.optString("type"))) continue;
                JSONArray parts=m.getJSONArray("content");
                for(int j=0;j<parts.length();j++){
                    JSONObject part=parts.getJSONObject(j);
                    if(!"output_text".equals(part.getString("type"))||action!=null) throw new IOException("Invalid reply");
                    action=new JSONObject(part.getString("text"));
                }
            }
            if(action==null) throw new IOException("No step");
            return action;
        } finally {conn.disconnect();}
    }
}
