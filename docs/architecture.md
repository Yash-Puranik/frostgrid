# FrostGrid application architecture

```text
Relief-centre operator
        |
        v
Browser presentation tier
        |
        v
API Gateway (HTTP boundary)
        |
        v
Central Lambda / application service
        |                    \
        v                     v
Repository / data tier    EventBridge
        |                  /       \
        v                 v         v
    DynamoDB              SNS       SQS
                                   |
                                   v
                            Background Lambda
                                   |
                                   v
                              DynamoDB
```

The central application service validates the request, then delegates persistence to the repository. The repository uses a conditional DynamoDB transaction so concurrent requests cannot reserve the same available stock. EventBridge publication happens after the transaction and is therefore a separate reliability boundary.
