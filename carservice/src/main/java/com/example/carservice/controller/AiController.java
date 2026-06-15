package com.example.carservice.controller;


import com.example.carservice.dto.AiChatRequest;
import com.example.carservice.service.AiService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/ai")
public class AiController {

    private final AiService aiService;

    public AiController(AiService aiService) {
        this.aiService = aiService;
    }

    @PostMapping("/chat")
    public ResponseEntity<String> chat(
            @RequestBody AiChatRequest request
    ){

        return ResponseEntity.ok(
                aiService.chat(
                        request.getMessage()
                )
        );
    }
}