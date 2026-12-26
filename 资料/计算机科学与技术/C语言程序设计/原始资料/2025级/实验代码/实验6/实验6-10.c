#include <stdio.h>
#include <string.h>

void reverse(char s[]);

void reverse(char s[]){
	int count=strlen(s);
	int i=0;
	char t; 
	for(i=0;i<count/2;i++){
		t=s[count-1-i];
		s[count-1-i]=s[i];
		s[i]=t;
	} 
}

int main(){
	char s[100];
	gets(s);
	reverse(s);
	int i;
	for(i=0;s[i] != '\0';i++){
		printf("%c",s[i]);
	}
	return 0;
}
