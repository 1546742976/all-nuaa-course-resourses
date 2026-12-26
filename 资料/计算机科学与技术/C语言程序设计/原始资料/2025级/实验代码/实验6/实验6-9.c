#include <stdio.h>

void my_strcpy(char s1[], char s2[]);

void my_strcpy(char s1[], char s2[]){
	int i=0;
	for(i=0;s1[i] != '\0';i++){
		s2[i]=s1[i];
	}
}

int main(){
	char s1[100];
	char s2[200];
	gets(s1); 
	my_strcpy(s1,s2);
	int i=0;
	for(i=0;s1[i] != '\0';i++){
		printf("%c",s1[i]);
	}
	return 0;
}
